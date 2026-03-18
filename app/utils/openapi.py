OPENAPI_SPEC = {
    "openapi": "3.0.3",
    "info": {"title": "IMDb Content System API", "version": "1.0.0"},
    "paths": {
        "/api/health": {"get": {"responses": {"200": {"description": "OK"}}}},
        "/api/openapi.json": {"get": {"responses": {"200": {"description": "OpenAPI spec"}}}},
        "/api/upload-csv": {"post": {"responses": {"200": {"description": "Ingested"}, "202": {"description": "Queued"}}}},
        "/api/movies": {"get": {"responses": {"200": {"description": "Paginated movies"}}}},
        "/api/task-status/{task_id}": {"get": {"responses": {"200": {"description": "Task status"}}}},
    },
}

