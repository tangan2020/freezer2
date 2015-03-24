===========
Freezer API
===========


Concepts and definitions
========================

*backup_id*
defined as "container_hostfqdn_backupname_tstamp_level" uniquely identifies a backup

*backup_set*
defined as "container_hostfqdn_backupname" identifies a group of related backups
which share the same container,hostfqdn and backupname

*backup_session*
is a group of backups related by dependency. Share container,hostfqdn, backupname

*backup_session_id*
utilizes the timestamp of the first (level 0) backup in the session
Identified by (container, hostfqdn, backupname, timestamp-of-level-0)


API routes
==========

GET /       List API version
GET /v1     JSON Home document, see http://tools.ietf.org/html/draft-nottingham-json-home-03

GET    /v1/backups(?limit,marker)     Lists backups
POST   /v1/backups                    Creates backup entry

GET    /v1/backups/{backup_id}        Get backup details
PATCH  /v1/backups/{backup_id}     Updates the specified backup
DELETE /v1/backups/{backup_id}     Deletes the specified backup


GET /v1/backup_sessions/                    Get a list of backup sessions (?limit,mark)
GET /v1/backup_sessions/{backup_session}    Get a list of backup sessions
GET /v1/backup_sessions/{backup_session}/{backup_session_id}     Get a backup_session detail



Backup info structure
=====================
NOTE: sizes are in MB

{
  "container": string,
  "host_name": string,
  "backup_name": string,
  "timestamp": int,
  "level": int,
  "backup_session": int,
  "max_level": int,
  "mode" : string,            (fs mongo mysql)
  "fs_real_path": string,
  "vol_snap_path": string,
  "total_broken_links" : int,
  "total_fs_files" : int,
  "total_directories" : int,
  "backup_size_uncompressed" : int,
  "backup_size_compressed" : int,
  "total_backup_session_size" : int,
  "compression_alg": string,            (gzip bzip xz)
  "encrypted": bool,
  "client_os": string
}

