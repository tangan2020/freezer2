job_schema = {
    "type": "object",
    "properties": {
        "job_action": {
            "type": "object",
            "properties": {
                "action": {"type": "string"},
                "mode": {"type": "string"},
                "src_file": {"type": "string"},
                "backup_name": {"type": "string"},
                "container": {"type": "string"}
            },
            "additionalProperties": True,
            "required": [
                "action"
            ]
        },
        "job_schedule": {
            "type": "object",
            "properties": {
                "time_created": {"type": "integer"},
                "time_started": {"type": "integer"},
                "time_ended": {"type": "integer"},
                "event": {"type": "string"},
                "status": {"type": "string"},
                "schedule_time": {"type": "string"},
                "schedule_period": {"type": "string"}
            },
            "additionalProperties": False,
        },
        "job_id": {"type": "string"},
        "client_id": {"type": "string"},
        "user_id": {"type": "string"},
        "description": {"type": "string"}
    },
    "additionalProperties": False,
    "required": [
        "job_action",
        "job_schedule",
        "job_id",
        "client_id",
        "user_id"
    ]
}

job_patch_schema = {
    "id": "/",
    "type": "object",
    "properties": {
        "job_action": {
            "id": "job_action",
            "type": "object",
            "properties": {
                "action": {
                    "id": "action",
                    "type": "string"
                },
                "mode": {
                    "id": "mode",
                    "type": "string"
                },
                "src_file": {
                    "id": "src_file",
                    "type": "string"
                },
                "backup_name": {
                    "id": "backup_name",
                    "type": "string"
                },
                "container": {
                    "id": "container",
                    "type": "string"
                }
            },
            "additionalProperties": True,
        },
        "job_schedule": {
            "id": "job_schedule",
            "type": "object",
            "properties": {
                "time_created": {
                    "id": "time_created",
                    "type": "integer"
                },
                "time_started": {
                    "id": "time_started",
                    "type": "integer"
                },
                "time_ended": {
                    "id": "time_ended",
                    "type": "integer"
                },
                "event": {
                    "id": "event",
                    "type": "string"
                },
                "status": {
                    "id": "status",
                    "type": "string"
                },
                "schedule_time": {
                    "id": "schedule_time",
                    "type": "string"
                },
                "schedule_period": {
                    "id": "schedule_period",
                    "type": "string"
                }
            },
            "additionalProperties": False,
        },
        "job_id": {
            "id": "job_id",
            "type": "string"
        },
        "client_id": {
            "id": "client_id",
            "type": "string"
        },
        "user_id": {
            "id": "user_id",
            "type": "string"
        },
        "description": {
            "id": "description",
            "type": "string"
        }
    },
    "additionalProperties": False,
}
