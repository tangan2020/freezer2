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
is a group of backups related by dependency.

*backup_session_id*
defined as the timestamp of the first (level 0) backup in the session


API routes
==========

GET /       List API version
GET /v1     JSON Home document, see http://tools.ietf.org/html/draft-nottingham-json-home-03

GET /v1/backups       List backups
POST /v1/backups      Create backup entry

GET /v1/backups/{backup_id}     Get backup details



Backup info structure
=====================
NOTE: sizes are in MB

{
  "container": string,
  "hostname": string,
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
  "compression_alg": string            (gzip bzip xz)
  "encrypted": bool
}

