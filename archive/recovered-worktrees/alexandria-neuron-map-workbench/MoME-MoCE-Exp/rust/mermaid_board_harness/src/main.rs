use serde_json::{json, Value};
use std::env;
use std::fs::{self, OpenOptions};
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Component, Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

const SERVICE_VERSION: &str = "alexandria.mermaid_board_harness.v0.1";

#[derive(Clone, Debug)]
struct Config {
    static_dir: PathBuf,
    data_dir: PathBuf,
    host: String,
    port: u16,
    ai_base_url: String,
    ai_model: String,
    ai_key_env: String,
}

#[derive(Debug)]
struct Request {
    method: String,
    path: String,
    body: Vec<u8>,
}

#[derive(Debug)]
struct Response {
    status: u16,
    content_type: String,
    body: Vec<u8>,
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        std::process::exit(1);
    }
}

fn run() -> Result<(), String> {
    let config = parse_args()?;
    fs::create_dir_all(&config.data_dir).map_err(|e| format!("create data dir: {e}"))?;
    let addr = format!("{}:{}", config.host, config.port);
    let listener = TcpListener::bind(&addr).map_err(|e| format!("bind {addr}: {e}"))?;
    println!("Alexandria Mermaid board harness listening on http://{addr}");
    println!("static_dir={} data_dir={}", config.static_dir.display(), config.data_dir.display());
    for stream in listener.incoming() {
        match stream {
            Ok(stream) => {
                let cfg = config.clone();
                std::thread::spawn(move || {
                    if let Err(error) = handle_connection(stream, &cfg) {
                        eprintln!("request error: {error}");
                    }
                });
            }
            Err(error) => eprintln!("connection error: {error}"),
        }
    }
    Ok(())
}

fn parse_args() -> Result<Config, String> {
    let mut args: Vec<String> = env::args().skip(1).collect();
    if args.first().map(|s| s.as_str()) == Some("serve") {
        args.remove(0);
    }
    let cwd = env::current_dir().map_err(|e| format!("cwd: {e}"))?;
    let mut static_dir = cwd.join("alexandria_mermaid_board");
    let mut data_dir = PathBuf::from(r"C:\ivy-data\alexandria\mermaid-board");
    let mut host = "127.0.0.1".to_string();
    let mut port: u16 = 8791;
    let mut ai_base_url = "http://127.0.0.1:14531/v1".to_string();
    let mut ai_model = "deepseek-v4-flash".to_string();
    let mut ai_key_env = "OPENCODE_GO_PROXY_KEY".to_string();

    let mut index = 0;
    while index < args.len() {
        match args[index].as_str() {
            "--static-dir" => {
                index += 1;
                static_dir = PathBuf::from(args.get(index).ok_or("--static-dir requires value")?);
            }
            "--data-dir" => {
                index += 1;
                data_dir = PathBuf::from(args.get(index).ok_or("--data-dir requires value")?);
            }
            "--host" => {
                index += 1;
                host = args.get(index).ok_or("--host requires value")?.clone();
            }
            "--port" => {
                index += 1;
                port = args
                    .get(index)
                    .ok_or("--port requires value")?
                    .parse()
                    .map_err(|e| format!("invalid --port: {e}"))?;
            }
            "--ai-base-url" => {
                index += 1;
                ai_base_url = args.get(index).ok_or("--ai-base-url requires value")?.clone();
            }
            "--ai-model" => {
                index += 1;
                ai_model = args.get(index).ok_or("--ai-model requires value")?.clone();
            }
            "--ai-key-env" => {
                index += 1;
                ai_key_env = args.get(index).ok_or("--ai-key-env requires value")?.clone();
            }
            "--help" | "-h" => {
                print_help();
                std::process::exit(0);
            }
            other => return Err(format!("unknown argument: {other}")),
        }
        index += 1;
    }
    Ok(Config {
        static_dir: absolutize(static_dir)?,
        data_dir: absolutize(data_dir)?,
        host,
        port,
        ai_base_url,
        ai_model,
        ai_key_env,
    })
}

fn print_help() {
    println!(
        "Usage: alexandria_mermaid_board_harness serve [--static-dir DIR] [--data-dir DIR] [--host HOST] [--port PORT] [--ai-base-url URL] [--ai-model MODEL] [--ai-key-env ENV]"
    );
}

fn absolutize(path: PathBuf) -> Result<PathBuf, String> {
    if path.is_absolute() {
        Ok(path)
    } else {
        env::current_dir()
            .map(|cwd| cwd.join(path))
            .map_err(|e| format!("absolutize path: {e}"))
    }
}

fn handle_connection(mut stream: TcpStream, config: &Config) -> Result<(), String> {
    let request = read_request(&mut stream)?;
    let response = route_request(&request, config).unwrap_or_else(|error| json_response(400, json!({"error":"bad_request","message":error})));
    write_response(&mut stream, response).map_err(|e| format!("write response: {e}"))
}

fn read_request(stream: &mut TcpStream) -> Result<Request, String> {
    let mut buffer = Vec::new();
    let mut temp = [0_u8; 4096];
    let header_end;
    loop {
        let read = stream.read(&mut temp).map_err(|e| format!("read: {e}"))?;
        if read == 0 {
            return Err("connection closed before headers".to_string());
        }
        buffer.extend_from_slice(&temp[..read]);
        if let Some(pos) = find_subsequence(&buffer, b"\r\n\r\n") {
            header_end = pos + 4;
            break;
        }
        if buffer.len() > 128 * 1024 {
            return Err("headers too large".to_string());
        }
    }
    let header_text = String::from_utf8_lossy(&buffer[..header_end]);
    let mut lines = header_text.lines();
    let request_line = lines.next().ok_or("missing request line")?;
    let mut parts = request_line.split_whitespace();
    let method = parts.next().unwrap_or("").to_string();
    let target = parts.next().unwrap_or("/");
    let path = target.split('?').next().unwrap_or("/").to_string();
    let mut content_length = 0_usize;
    for line in lines {
        if let Some((name, value)) = line.split_once(':') {
            if name.eq_ignore_ascii_case("content-length") {
                content_length = value.trim().parse().unwrap_or(0);
            }
        }
    }
    if content_length > 8 * 1024 * 1024 {
        return Err("body too large".to_string());
    }
    while buffer.len() < header_end + content_length {
        let read = stream.read(&mut temp).map_err(|e| format!("read body: {e}"))?;
        if read == 0 {
            break;
        }
        buffer.extend_from_slice(&temp[..read]);
    }
    let body = buffer[header_end..std::cmp::min(buffer.len(), header_end + content_length)].to_vec();
    Ok(Request { method, path, body })
}

fn route_request(request: &Request, config: &Config) -> Result<Response, String> {
    if request.method == "OPTIONS" {
        return Ok(Response {
            status: 204,
            content_type: "text/plain".to_string(),
            body: Vec::new(),
        });
    }
    match (request.method.as_str(), request.path.as_str()) {
        ("GET", "/api/health") => Ok(json_response(200, json!({
            "ok": true,
            "service_version": SERVICE_VERSION,
            "time": unix_time_ms(),
            "data_dir": config.data_dir,
            "static_dir": config.static_dir,
            "endpoints": [
                {"method":"GET","path":"/api/health"},
                {"method":"GET","path":"/api/board"},
                {"method":"POST","path":"/api/board"},
                {"method":"GET","path":"/api/events"},
                {"method":"POST","path":"/api/events"},
                {"method":"GET","path":"/api/ops"},
                {"method":"POST","path":"/api/ops"},
                {"method":"GET","path":"/api/snapshots"},
                {"method":"POST","path":"/api/snapshots"},
                {"method":"GET","path":"/api/ai/health"},
                {"method":"POST","path":"/api/ai/ops"}
            ],
            "ai": {
                "base_url": config.ai_base_url,
                "model": config.ai_model,
                "token_present": proxy_token(&config.ai_key_env).is_some(),
                "key_env": config.ai_key_env
            }
        }))),
        ("GET", "/api/board") => Ok(load_board(config)),
        ("POST", "/api/board") => save_board(config, &request.body),
        ("GET", "/api/events") => Ok(load_jsonl(config, "events.jsonl", "events")),
        ("POST", "/api/events") => append_jsonl_endpoint(config, "events.jsonl", &request.body),
        ("GET", "/api/ops") => Ok(load_jsonl(config, "ops.jsonl", "ops_queue")),
        ("POST", "/api/ops") => append_jsonl_endpoint(config, "ops.jsonl", &request.body),
        ("GET", "/api/snapshots") => Ok(list_snapshots(config)),
        ("POST", "/api/snapshots") => save_snapshot(config, &request.body),
        ("GET", "/api/ai/health") => Ok(ai_health(config)),
        ("POST", "/api/ai/ops") => ai_ops(config, &request.body),
        _ if request.method == "GET" => serve_static(config, &request.path),
        _ => Ok(json_response(404, json!({"error":"not_found","path":request.path}))),
    }
}

fn load_board(config: &Config) -> Response {
    let board_path = config.data_dir.join("board.json");
    if !board_path.exists() {
        return json_response(200, json!({
            "service_version": SERVICE_VERSION,
            "source": null,
            "document": null,
            "exists": false
        }));
    }
    match fs::read_to_string(&board_path) {
        Ok(text) => match serde_json::from_str::<Value>(&text) {
            Ok(value) => json_response(200, value),
            Err(error) => json_response(500, json!({"error":"invalid_board_json","message":error.to_string()})),
        },
        Err(error) => json_response(500, json!({"error":"read_failed","message":error.to_string()})),
    }
}

fn save_board(config: &Config, body: &[u8]) -> Result<Response, String> {
    let mut value: Value = serde_json::from_slice(body).map_err(|e| format!("invalid json: {e}"))?;
    if !value.is_object() {
        return Err("board payload must be object".to_string());
    }
    value["service_version"] = json!(SERVICE_VERSION);
    value["saved_at_ms"] = json!(unix_time_ms());
    fs::create_dir_all(&config.data_dir).map_err(|e| format!("create data dir: {e}"))?;
    let board_path = config.data_dir.join("board.json");
    let tmp_path = config.data_dir.join("board.json.tmp");
    fs::write(&tmp_path, serde_json::to_vec_pretty(&value).map_err(|e| e.to_string())?)
        .map_err(|e| format!("write board tmp: {e}"))?;
    fs::rename(&tmp_path, &board_path).map_err(|e| format!("replace board: {e}"))?;
    if let Some(source) = value.get("source").and_then(|v| v.as_str()) {
        fs::write(config.data_dir.join("board.mmd"), source).map_err(|e| format!("write board.mmd: {e}"))?;
    }
    append_jsonl(config, "events.jsonl", &json!({"at_ms": unix_time_ms(), "event":"board_saved"}))?;
    Ok(json_response(200, json!({"saved": true, "path": board_path, "service_version": SERVICE_VERSION})))
}

fn save_snapshot(config: &Config, body: &[u8]) -> Result<Response, String> {
    let mut value: Value = serde_json::from_slice(body).map_err(|e| format!("invalid json: {e}"))?;
    if !value.is_object() {
        return Err("snapshot payload must be object".to_string());
    }
    let at_ms = unix_time_ms();
    value["service_version"] = json!(SERVICE_VERSION);
    value["snapshot_at_ms"] = json!(at_ms);
    let dir = config.data_dir.join("snapshots");
    fs::create_dir_all(&dir).map_err(|e| format!("create snapshots dir: {e}"))?;
    let file_name = format!("snapshot_{at_ms}.json");
    let path = dir.join(&file_name);
    fs::write(&path, serde_json::to_vec_pretty(&value).map_err(|e| e.to_string())?)
        .map_err(|e| format!("write snapshot: {e}"))?;
    append_jsonl(config, "events.jsonl", &json!({"at_ms": at_ms, "event":"snapshot_saved", "file": file_name}))?;
    Ok(json_response(200, json!({"saved": true, "file": file_name, "snapshot_at_ms": at_ms})))
}

fn list_snapshots(config: &Config) -> Response {
    let dir = config.data_dir.join("snapshots");
    if !dir.exists() {
        return json_response(200, json!({"snapshots": []}));
    }
    let mut snapshots = Vec::new();
    if let Ok(entries) = fs::read_dir(&dir) {
        for entry in entries.flatten() {
            let path = entry.path();
            if path.extension().and_then(|v| v.to_str()) != Some("json") {
                continue;
            }
            let Ok(text) = fs::read_to_string(&path) else { continue; };
            let Ok(payload) = serde_json::from_str::<Value>(&text) else { continue; };
            let document = payload.get("document").cloned().unwrap_or(json!({}));
            let nodes = document.get("nodes").and_then(|v| v.as_array()).map(|v| v.len()).unwrap_or(0);
            let edges = document.get("edges").and_then(|v| v.as_array()).map(|v| v.len()).unwrap_or(0);
            snapshots.push(json!({
                "file": path.file_name().and_then(|v| v.to_str()).unwrap_or("snapshot.json"),
                "snapshot_at_ms": payload.get("snapshot_at_ms").and_then(|v| v.as_u64()).unwrap_or(0),
                "saved_at": payload.get("saved_at").cloned().unwrap_or(json!(null)),
                "title": document.get("title").and_then(|v| v.as_str()).unwrap_or("Board snapshot"),
                "node_count": nodes,
                "edge_count": edges,
                "payload": payload,
            }));
        }
    }
    snapshots.sort_by(|a, b| b.get("snapshot_at_ms").and_then(|v| v.as_u64()).unwrap_or(0).cmp(&a.get("snapshot_at_ms").and_then(|v| v.as_u64()).unwrap_or(0)));
    snapshots.truncate(50);
    json_response(200, json!({"snapshots": snapshots}))
}

fn load_jsonl(config: &Config, file_name: &str, key: &str) -> Response {
    let path = config.data_dir.join(file_name);
    if !path.exists() {
        return json_response(200, json!({key: []}));
    }
    let text = fs::read_to_string(path).unwrap_or_default();
    let items: Vec<Value> = text
        .lines()
        .rev()
        .take(200)
        .filter_map(|line| serde_json::from_str::<Value>(line).ok())
        .collect();
    json_response(200, json!({key: items}))
}

fn append_jsonl_endpoint(config: &Config, file_name: &str, body: &[u8]) -> Result<Response, String> {
    let value: Value = serde_json::from_slice(body).map_err(|e| format!("invalid json: {e}"))?;
    append_jsonl(config, file_name, &json!({"at_ms": unix_time_ms(), "payload": value}))?;
    Ok(json_response(200, json!({"saved": true, "file": file_name})))
}

fn append_jsonl(config: &Config, file_name: &str, value: &Value) -> Result<(), String> {
    fs::create_dir_all(&config.data_dir).map_err(|e| format!("create data dir: {e}"))?;
    let mut file = OpenOptions::new()
        .create(true)
        .append(true)
        .open(config.data_dir.join(file_name))
        .map_err(|e| format!("open {file_name}: {e}"))?;
    let mut line = serde_json::to_string(value).map_err(|e| format!("serialize jsonl: {e}"))?;
    line.push('\n');
    file.write_all(line.as_bytes()).map_err(|e| format!("append {file_name}: {e}"))
}

fn ai_health(config: &Config) -> Response {
    json_response(200, json!({
        "ok": true,
        "service_version": SERVICE_VERSION,
        "model": config.ai_model,
        "base_url": config.ai_base_url,
        "token_present": proxy_token(&config.ai_key_env).is_some(),
        "role": "narrow local proxy for board-side AI ops; secrets stay server-side"
    }))
}

fn ai_ops(config: &Config, body: &[u8]) -> Result<Response, String> {
    let payload: Value = serde_json::from_slice(body).map_err(|e| format!("invalid json: {e}"))?;
    let instruction = payload
        .get("instruction")
        .and_then(|v| v.as_str())
        .unwrap_or("Improve the board by proposing a small, safe graph patch.");
    let selected_id = payload.get("selected_id").and_then(|v| v.as_str()).unwrap_or("");
    let document = payload.get("document").cloned().unwrap_or(json!({}));
    let source = payload.get("source").and_then(|v| v.as_str()).unwrap_or("");
    let source_excerpt: String = source.chars().take(16_000).collect();
    let document_text = serde_json::to_string(&document).map_err(|e| format!("serialize board document: {e}"))?;
    let document_excerpt: String = document_text.chars().take(42_000).collect();
    let prompt = format!(
        "Board-side Mermaid control agent task.\n\nUser instruction:\n{instruction}\n\nSelected node id: {selected_id}\n\nReturn only one JSON object with this shape:\n{{\"rationale\":\"short reason\",\"ops\":[...]}}\n\nAllowed ops: update_board, add_node, update_node, update_status, add_edge, update_edge, add_group, set_direction.\nAllowed node types: memory, briefing, route_proof, task, agent_run, checkpoint, repo, decision, note, source.\nAllowed statuses: proposed, active, blocked, running, done, stale, rejected.\nAllowed edge relations: related_to, supports, blocks, depends_on, grounds, produces, proves, supersedes, contains, next.\nDo not delete nodes or edges. Do not claim execution happened. Prefer small inspectable patches. Keep IDs lowercase_snake_case.\n\nCurrent BoardDocument JSON excerpt:\n{document_excerpt}\n\nCurrent Mermaid source excerpt:\n{source_excerpt}\n"
    );
    let upstream_payload = json!({
        "model": config.ai_model,
        "instructions": "You are DeepSeek v4 Flash acting as a board-side graph patch agent. Return only valid JSON. Do not emit markdown. Do not answer conversationally. Your JSON must contain an ops array compatible with the board reducer.",
        "input": prompt,
        "temperature": 0,
        "max_output_tokens": 2600,
        "store": false
    });
    let token = proxy_token(&config.ai_key_env);
    let url = format!("{}/responses", config.ai_base_url.trim_end_matches('/'));
    let raw = http_post_json(&url, &upstream_payload, token.as_deref())?;
    append_jsonl(config, "ai_ops.jsonl", &json!({
        "at_ms": unix_time_ms(),
        "model": config.ai_model,
        "instruction": instruction,
        "selected_id": selected_id,
        "raw": raw
    }))?;
    Ok(json_response(200, json!({
        "ok": true,
        "model": config.ai_model,
        "base_url": config.ai_base_url,
        "raw": raw
    })))
}

fn proxy_token(env_name: &str) -> Option<String> {
    if let Ok(value) = env::var(env_name) {
        let trimmed = value.trim();
        if !trimmed.is_empty() {
            return Some(trimmed.to_string());
        }
    }
    let home = env::var("CODEX_HOME")
        .map(PathBuf::from)
        .or_else(|_| env::var("USERPROFILE").map(PathBuf::from))
        .or_else(|_| env::var("HOME").map(PathBuf::from))
        .ok()?;
    let path = home.join(".codex").join("tmp").join("opencode-go-proxy.token");
    fs::read_to_string(path).ok().map(|s| s.trim().to_string()).filter(|s| !s.is_empty())
}

fn http_post_json(url: &str, payload: &Value, bearer_token: Option<&str>) -> Result<Value, String> {
    let parsed = parse_http_url(url)?;
    let body = serde_json::to_vec(payload).map_err(|e| format!("serialize request: {e}"))?;
    let mut stream = TcpStream::connect((parsed.host.as_str(), parsed.port)).map_err(|e| format!("connect {}:{} failed: {e}", parsed.host, parsed.port))?;
    let mut headers = format!(
        "POST {} HTTP/1.1\r\nHost: {}:{}\r\nContent-Type: application/json\r\nAccept: application/json\r\nContent-Length: {}\r\nConnection: close\r\n",
        parsed.path,
        parsed.host,
        parsed.port,
        body.len()
    );
    if let Some(token) = bearer_token {
        headers.push_str(&format!("Authorization: Bearer {}\r\n", token));
    }
    headers.push_str("\r\n");
    stream.write_all(headers.as_bytes()).map_err(|e| format!("write request headers: {e}"))?;
    stream.write_all(&body).map_err(|e| format!("write request body: {e}"))?;
    let mut response = Vec::new();
    stream.read_to_end(&mut response).map_err(|e| format!("read upstream response: {e}"))?;
    let header_end = find_subsequence(&response, b"\r\n\r\n").ok_or("upstream response missing header terminator")? + 4;
    let header = String::from_utf8_lossy(&response[..header_end]);
    let status_line = header.lines().next().unwrap_or("");
    let status = status_line.split_whitespace().nth(1).and_then(|s| s.parse::<u16>().ok()).unwrap_or(0);
    let body_bytes = &response[header_end..];
    if !(200..300).contains(&status) {
        let text = String::from_utf8_lossy(body_bytes);
        return Err(format!("upstream HTTP {status}: {}", text.chars().take(800).collect::<String>()));
    }
    serde_json::from_slice(body_bytes).map_err(|e| format!("parse upstream json: {e}; body={}", String::from_utf8_lossy(body_bytes).chars().take(300).collect::<String>()))
}

struct ParsedHttpUrl {
    host: String,
    port: u16,
    path: String,
}

fn parse_http_url(url: &str) -> Result<ParsedHttpUrl, String> {
    let rest = url.strip_prefix("http://").ok_or("only http:// AI proxy URLs are supported")?;
    let (authority, path) = match rest.split_once('/') {
        Some((authority, path)) => (authority, format!("/{path}")),
        None => (rest, "/".to_string()),
    };
    let (host, port) = match authority.rsplit_once(':') {
        Some((host, port)) => (host.to_string(), port.parse::<u16>().map_err(|e| format!("invalid port: {e}"))?),
        None => (authority.to_string(), 80),
    };
    if host.is_empty() {
        return Err("AI proxy host is empty".to_string());
    }
    let loopback_host = host.trim_matches(|ch| ch == '[' || ch == ']');
    if !matches!(loopback_host, "127.0.0.1" | "localhost" | "::1") {
        return Err("AI proxy URL must be loopback so bearer tokens are not sent off-machine".to_string());
    }
    Ok(ParsedHttpUrl { host, port, path })
}

fn serve_static(config: &Config, raw_path: &str) -> Result<Response, String> {
    let path = if raw_path == "/" { "/index.html" } else { raw_path };
    let sanitized = sanitize_static_path(path)?;
    let full_path = config.static_dir.join(sanitized);
    if !full_path.exists() || !full_path.is_file() {
        return Ok(json_response(404, json!({"error":"not_found","path":raw_path})));
    }
    let body = fs::read(&full_path).map_err(|e| format!("read static file: {e}"))?;
    Ok(Response {
        status: 200,
        content_type: content_type(&full_path).to_string(),
        body,
    })
}

fn sanitize_static_path(raw_path: &str) -> Result<PathBuf, String> {
    let trimmed = raw_path.trim_start_matches('/');
    let mut out = PathBuf::new();
    for component in Path::new(trimmed).components() {
        match component {
            Component::Normal(part) => out.push(part),
            Component::CurDir => {}
            _ => return Err("invalid static path".to_string()),
        }
    }
    Ok(out)
}

fn content_type(path: &Path) -> &'static str {
    match path.extension().and_then(|s| s.to_str()).unwrap_or("") {
        "html" => "text/html; charset=utf-8",
        "css" => "text/css; charset=utf-8",
        "js" | "mjs" => "text/javascript; charset=utf-8",
        "json" => "application/json; charset=utf-8",
        "svg" => "image/svg+xml",
        "png" => "image/png",
        "ico" => "image/x-icon",
        _ => "application/octet-stream",
    }
}

fn json_response(status: u16, value: Value) -> Response {
    Response {
        status,
        content_type: "application/json; charset=utf-8".to_string(),
        body: serde_json::to_vec_pretty(&value).unwrap_or_else(|_| b"{}".to_vec()),
    }
}

fn write_response(stream: &mut TcpStream, response: Response) -> std::io::Result<()> {
    let status_text = match response.status {
        200 => "OK",
        204 => "No Content",
        400 => "Bad Request",
        404 => "Not Found",
        500 => "Internal Server Error",
        _ => "OK",
    };
    write!(
        stream,
        "HTTP/1.1 {} {}\r\nContent-Type: {}\r\nContent-Length: {}\r\nAccess-Control-Allow-Origin: *\r\nAccess-Control-Allow-Methods: GET, POST, OPTIONS\r\nAccess-Control-Allow-Headers: Content-Type\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n",
        response.status,
        status_text,
        response.content_type,
        response.body.len()
    )?;
    stream.write_all(&response.body)
}

fn find_subsequence(haystack: &[u8], needle: &[u8]) -> Option<usize> {
    haystack.windows(needle.len()).position(|window| window == needle)
}

fn unix_time_ms() -> u128 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis()
}
