"""
Copyright 2015 Hewlett-Packard

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

This product includes cryptographic software written by Eric Young
(eay@cryptsoft.com). This product includes software written by Tim
Hudson (tjh@cryptsoft.com).
========================================================================
"""


job_schema = {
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
            "required": [
                "action"
            ]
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
                    "type": "string",
                    "enum": ["", "stop", "start", "abort", "remove"]
                },
                "status": {
                    "id": "status",
                    "type": "string",
                    "enum": ["stop", "scheduled", "running", "aborting", "removed"]
                },
                "result": {
                    "id": "result",
                    "type": "string",
                    "enum": ["", "success", "fail", "aborted"]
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
            "pattern": "^[\w-]+$",
            "type": "string"
        },
        "client_id": {
            "id": "client_id",
            "pattern": "^[\w-]+$",
            "type": "string"
        },
        "user_id": {
            "id": "user_id",
            "pattern": "^[\w-]+$",
            "type": "string"
        },
        "description": {
            "id": "description",
            "type": "string"
        }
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
            "additionalProperties": True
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
                    "type": "string",
                    "enum": ["", "stop", "start", "abort", "remove"]
                },
                "status": {
                    "id": "status",
                    "type": "string",
                    "enum": ["stop", "scheduled", "running", "aborting", "removed"]
                },
                "result": {
                    "id": "result",
                    "type": "string",
                    "enum": ["", "success", "fail", "aborted"]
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
    "additionalProperties": False
}
