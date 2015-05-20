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


class Mappings:

    clients_mapping = {
            u'properties': {
                u'client': {
                    u'properties': {
                        u'client_id': {
                            u'index': u'not_analyzed',
                            u'type': u'string',
                        },
                        u'config_id': {
                            u'index': u'not_analyzed',
                            u'type': u'string',
                        },
                        u'description': {
                            u'type': u'string',
                        },
                    },
                },
                u'user_id': {
                    u'index': u'not_analyzed',
                    u'type': u'string',
                },
            },
        }

    backups_mapping = {
            u'properties': {
                u'backup_id': {
                    u'type': u'string',
                },
                u'backup_metadata': {
                    u'properties': {
                        u'backup_name': {
                            u'index': u'not_analyzed',
                            u'type': u'string',
                        },
                        u'backup_session': {
                            u'type': u'long',
                        },
                        u'backup_size_compressed': {
                            u'type': u'long',
                        },
                        u'backup_size_uncompressed': {
                            u'type': u'long',
                        },
                        u'broken_links': {
                            u'index': u'not_analyzed',
                            u'type': u'string',
                        },
                        u'cli': {
                            u'type': u'string',
                        },
                        u'client_os': {
                            u'type': u'string',
                        },
                        u'compression_alg': {
                            u'type': u'string',
                        },
                        u'container': {
                            u'index': u'not_analyzed',
                            u'type': u'string',
                        },
                        u'encrypted': {
                            u'type': u'boolean',
                        },
                        u'excluded_files': {
                            u'type': u'string',
                        },
                        u'fs_real_path': {
                            u'type': u'string',
                        },
                        u'host_name': {
                            u'index': u'not_analyzed',
                            u'type': u'string',
                        },
                        u'level': {
                            u'type': u'long',
                        },
                        u'max_level': {
                            u'type': u'long',
                        },
                        u'mode': {
                            u'type': u'string',
                        },
                        u'timestamp': {
                            u'type': u'long',
                        },
                        u'total_backup_session_size': {
                            u'type': u'long',
                        },
                        u'total_broken_links': {
                            u'type': u'long',
                        },
                        u'total_directories': {
                            u'type': u'long',
                        },
                        u'total_fs_files': {
                            u'type': u'long',
                        },
                        u'version': {
                            u'type': u'string',
                        },
                        u'vol_snap_path': {
                            u'type': u'string',
                        },
                    },
                },
                u'user_id': {
                    u'index': u'not_analyzed',
                    u'type': u'string',
                },
                u'user_name': {
                    u'type': u'string',
                },
            },
        }


    actions_mapping = {
            u'properties': {
                u'action': {
                    u'properties': {
                        u'action_id': {
                            u'index': u'not_analyzed',
                            u'type': u'string',
                        },
                        u'client_id': {
                            u'index': u'not_analyzed',
                            u'type': u'string',
                        },
                        u'description': {
                            u'type': u'string',
                        },
                        u'job': {
                            u'properties': {
                                u'action': {
                                    u'type': u'string',
                                },
                                u'backup-name': {
                                    u'type': u'string',
                                },
                                u'container': {
                                    u'type': u'string',
                                },
                                u'max_cpu_priority': {
                                    u'type': u'boolean',
                                },
                                u'restore-abs-path': {
                                    u'type': u'string',
                                },
                                u'restore-from-host': {
                                    u'type': u'string',
                                },
                            },
                        },
                        u'status': {
                            u'type': u'string',
                        },
                        u'time_created': {
                            u'type': u'long',
                        },
                        u'time_ended': {
                            u'type': u'long',
                        },
                        u'time_started': {
                            u'type': u'long',
                        },
                    },
                },
                u'user_id': {
                    u'index': u'not_analyzed',
                    u'type': u'string',
                },
            },
        }


    @staticmethod
    def get_mappings():
        mapping_data = {
            u'mappings':
                {
                    u'actions': Mappings.actions_mapping,
                    u'backups': Mappings.backups_mapping,
                    u'clients': Mappings.clients_mapping
                }
        }

        return mapping_data
