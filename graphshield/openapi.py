"""OpenAPI 3.1.0 Specification & Embedded Swagger UI Renderer for GraphShield v4.0 Production."""

from __future__ import annotations

from typing import Any, Dict


def build_openapi_spec() -> Dict[str, Any]:
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "GraphShield Core Banking Real-time AML & Anti-Mule API",
            "version": "4.0.0",
            "description": (
                "Production-grade Real-time Graph Intelligence Middleware compliant with "
                "QĐ 2345/QĐ-NHNN, Nghị định 13/2023/NĐ-CP (AES-256-GCM Privacy Vault + Salted HMAC-SHA256), "
                "and Luật Phòng chống rửa tiền 14/2022/QH15."
            ),
        },
        "servers": [{"url": "/", "description": "Current GraphShield Instance"}],
        "components": {
            "securitySchemes": {
                "BearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
                "ApiKeyAuth": {"type": "apiKey", "in": "header", "name": "X-API-Key"},
            },
            "schemas": {
                "TransactionIngest": {
                    "type": "object",
                    "required": ["source_id", "target_id", "amount"],
                    "properties": {
                        "source_id": {"type": "string", "example": "VICTIM_HOA"},
                        "target_id": {"type": "string", "example": "MULE_5"},
                        "amount": {"type": "number", "example": 9600000},
                        "channel": {"type": "string", "enum": ["VietQR", "NAPAS247", "INTERNAL", "IBFT"]},
                        "target_kyc": {"type": "string", "enum": ["VERIFIED_CHIP", "ENTERPRISE", "BASIC", "UNVERIFIED", "FAKE_ID"]},
                        "target_age_days": {"type": "integer", "example": 3},
                    },
                },
                "FreezeRequest": {
                    "type": "object",
                    "properties": {
                        "mode": {"type": "string", "enum": ["auto_ring", "single"], "default": "auto_ring"},
                        "account_id": {"type": "string", "example": "MULE_1"},
                        "reason": {"type": "string", "example": "Điều 11 QĐ 2345/QĐ-NHNN"},
                    },
                },
                "VaultRevealRequest": {
                    "type": "object",
                    "required": ["account_id"],
                    "properties": {
                        "account_id": {"type": "string", "example": "MULE_1"},
                        "reason": {"type": "string", "example": "Xác minh hồ sơ nghi vấn theo QĐ 2345"},
                    },
                },
            },
        },
        "paths": {
            "/healthz": {"get": {"summary": "Kubernetes Liveness Probe", "tags": ["Operations"], "responses": {"200": {"description": "Alive"}}}},
            "/readyz": {"get": {"summary": "Kubernetes Readiness Probe (DB WAL, AES-256-GCM Vault, Circuit Breaker)", "tags": ["Operations"], "responses": {"200": {"description": "Ready"}, "503": {"description": "Degraded"}}}},
            "/metrics": {"get": {"summary": "Prometheus Metrics Exposition", "tags": ["Observability"], "responses": {"200": {"description": "Prometheus text format"}}}},
            "/api/v1/auth/session": {
                "post": {
                    "summary": "Issue scoped HS256 JWT session token for RBAC role",
                    "tags": ["Security & RBAC"],
                    "responses": {"200": {"description": "Signed HS256 JWT returned"}},
                }
            },
            "/api/v1/transactions": {
                "post": {
                    "summary": "Ingest live VietQR/NAPAS 24/7 transaction (Idempotent & Pydantic-validated)",
                    "tags": ["AML Engine"],
                    "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}],
                    "parameters": [{"name": "Idempotency-Key", "in": "header", "required": False, "schema": {"type": "string"}}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/TransactionIngest"}}}},
                    "responses": {"200": {"description": "Ingested & evaluated"}, "422": {"description": "RFC 7807 validation error"}, "429": {"description": "Rate limit exceeded"}},
                }
            },
            "/api/v1/freeze": {
                "post": {
                    "summary": "Freeze single account or detected Mule/Cycle Ring with HMAC-SHA256 NAPAS receipt",
                    "tags": ["Active Intervention"],
                    "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}],
                    "requestBody": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/FreezeRequest"}}}},
                    "responses": {"200": {"description": "Signed NAPAS-FRZ receipt"}},
                }
            },
            "/api/v1/privacy/reveal": {
                "post": {
                    "summary": "Decrypt AES-256-GCM Privacy Vault record (AML_COMPLIANCE_OFFICER / NHNN_AUDITOR only)",
                    "tags": ["Nghị định 13 Privacy"],
                    "security": [{"BearerAuth": []}, {"ApiKeyAuth": []}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/VaultRevealRequest"}}}},
                    "responses": {"200": {"description": "Decrypted KYC record + Hash-chained audit entry"}, "403": {"description": "RBAC insufficient role"}},
                }
            },
            "/api/v1/audit/verify": {
                "get": {
                    "summary": "Cryptographically verify SHA-256 Hash-Chained Audit Ledger from Genesis to Tip",
                    "tags": ["Compliance & Audit"],
                    "responses": {"200": {"description": "Chain verification status"}},
                }
            },
            "/api/v1/compliance/str-report": {
                "get": {
                    "summary": "Export Luật PCRT 14/2022/QH15 Suspicious Transaction Report (STR) Dossier",
                    "tags": ["Compliance & Audit"],
                    "responses": {"200": {"description": "Formal STR JSON package with subgraph evidence"}},
                }
            },
        },
    }


SWAGGER_UI_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>GraphShield v4.0 — OpenAPI 3.1 Documentation</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css" />
  <style>body { margin: 0; background: #f8fafc; }</style>
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = function() {
      SwaggerUIBundle({ url: '/api/openapi.json', dom_id: '#swagger-ui', deepLinking: true });
    };
  </script>
</body>
</html>
"""
