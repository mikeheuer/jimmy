import Foundation

actor JimAPIClient {
    private let baseURL: URL
    private let session: URLSession

    init(baseURL: String = "http://127.0.0.1:8424") {
        self.baseURL = URL(string: baseURL)!
        let config = URLSessionConfiguration.default
        config.timeoutIntervalForRequest = 120
        self.session = URLSession(configuration: config)
    }

    // MARK: - Health

    func healthCheck() async throws -> Bool {
        let url = baseURL.appendingPathComponent("health")
        let (data, response) = try await session.data(from: url)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200 else {
            return false
        }
        let health = try JSONDecoder().decode(HealthResponse.self, from: data)
        return health.status == "ok"
    }

    func getStatus() async throws -> StatusResponse {
        let url = baseURL.appendingPathComponent("status")
        let (data, _) = try await session.data(from: url)
        return try JSONDecoder().decode(StatusResponse.self, from: data)
    }

    // MARK: - Chat

    func chat(message: String, conversationId: String? = nil) async throws -> ConversationResponse {
        let url = baseURL.appendingPathComponent("chat")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        var body: [String: Any] = ["message": message]
        if let convId = conversationId {
            body["conversation_id"] = convId
        }
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200 else {
            let statusCode = (response as? HTTPURLResponse)?.statusCode ?? -1
            throw JimAPIError.serverError(statusCode: statusCode)
        }

        return try JSONDecoder().decode(ConversationResponse.self, from: data)
    }

    // MARK: - Dashboard

    func getDashboard() async throws -> DashboardData {
        let url = baseURL.appendingPathComponent("dashboard")
        let (data, _) = try await session.data(from: url)
        return try JSONDecoder().decode(DashboardData.self, from: data)
    }

    // MARK: - Document Generation

    func createWordDoc(title: String, sections: [[String: Any]], filename: String? = nil) async throws -> DocumentResult {
        return try await postJSON(path: "docs/word", body: {
            var b: [String: Any] = ["title": title, "sections": sections]
            if let f = filename { b["filename"] = f }
            return b
        }())
    }

    func createExcel(title: String, sheets: [[String: Any]], filename: String? = nil) async throws -> DocumentResult {
        return try await postJSON(path: "docs/excel", body: {
            var b: [String: Any] = ["title": title, "sheets": sheets]
            if let f = filename { b["filename"] = f }
            return b
        }())
    }

    // MARK: - Workspaces

    func getWorkspaces() async throws -> [WorkspaceInfo] {
        let url = baseURL.appendingPathComponent("workspaces")
        let (data, _) = try await session.data(from: url)
        struct Resp: Codable { let workspaces: [WorkspaceInfo] }
        return try JSONDecoder().decode(Resp.self, from: data).workspaces
    }

    func addWorkspace(path: String, alias: String?) async throws -> WorkspaceInfo {
        var body: [String: Any] = ["path": path]
        if let a = alias { body["alias"] = a }
        return try await postJSON(path: "workspaces", body: body)
    }

    func removeWorkspace(alias: String) async throws {
        let url = baseURL.appendingPathComponent("workspaces/\(alias)")
        var request = URLRequest(url: url)
        request.httpMethod = "DELETE"
        let (_, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200 else {
            throw JimAPIError.serverError(statusCode: (response as? HTTPURLResponse)?.statusCode ?? -1)
        }
    }

    // MARK: - MCP Servers

    func addMCPServer(name: String, command: String, args: [String], env: [String: String] = [:]) async throws {
        let body: [String: Any] = [
            "name": name,
            "command": command,
            "args": args,
            "env": env,
        ]
        let _: [String: AnyCodable] = try await postJSON(path: "mcp/servers", body: body)
    }

    func removeMCPServer(name: String) async throws {
        let url = baseURL.appendingPathComponent("mcp/servers/\(name)")
        var request = URLRequest(url: url)
        request.httpMethod = "DELETE"
        let (_, _) = try await session.data(for: request)
    }

    // MARK: - Helpers

    private func postJSON<T: Codable>(path: String, body: [String: Any]) async throws -> T {
        let url = baseURL.appendingPathComponent(path)
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200 else {
            let statusCode = (response as? HTTPURLResponse)?.statusCode ?? -1
            throw JimAPIError.serverError(statusCode: statusCode)
        }
        return try JSONDecoder().decode(T.self, from: data)
    }
}

struct DocumentResult: Codable {
    let path: String
    let filename: String
}

enum JimAPIError: LocalizedError {
    case serverError(statusCode: Int)
    case connectionFailed

    var errorDescription: String? {
        switch self {
        case .serverError(let code): return "Server returned status \(code)"
        case .connectionFailed: return "Cannot connect to Jim backend"
        }
    }
}
