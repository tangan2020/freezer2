function hideEverything() {
    // Common controls
    $("#id_backup_name").closest(".form-group").hide();
    $("#id_container").closest(".form-group").hide();
    $("#id_path_to_backup").closest(".form-group").hide();

    // Backup specific controls
    $("#id_mysql_conf").closest(".form-group").hide();
    $("#id_compression").closest(".form-group").hide();
    $("#id_optimize").closest(".form-group").hide();
    $("#id_upload_limit").closest(".form-group").hide();
    $("#id_dereference_symlink").closest(".form-group").hide();
    $("#id_max_segment_size").closest(".form-group").hide();
    $("#id_dst_file").closest(".form-group").hide();
    $("#id_mode").closest(".form-group").hide();
    $("#id_sql_server_conf").closest(".form-group").hide();
    $("#id_cinder_vol_id").closest(".form-group").hide();
    $("#id_nova_inst_id").closest(".form-group").hide();
    $("#id_hostname").closest(".form-group").hide();

    // Restore specific controls
    $("#id_download_limit").closest(".form-group").hide();
    $("#id_restore_abs_path").closest(".form-group").hide();
    $("#id_restore_from_host").closest(".form-group").hide();
    $("#id_restore_from_date").closest(".form-group").hide();

    // Admin specific controls
    $("#id_remove_older_than").closest(".form-group").hide();
    $("#id_remove_from_date").closest(".form-group").hide();
    $("#id_get_object").closest(".form-group").hide();

}

function showAdminOptions() {
    $("#id_remove_older_than").closest(".form-group").show();
    $("#id_remove_from_date").closest(".form-group").show();
    $("#id_get_object").closest(".form-group").show();
}

function showBackupOptions() {
    $("#id_is_windows").closest(".form-group").show();
    $("#id_mode").closest(".form-group").show();
    $("#id_upload").closest(".form-group").show();
    $("#id_container").closest(".form-group").show();
    $("#id_use_snapshot").closest(".form-group").show();
    $("#id_path_to_backup").closest(".form-group").show();
    $("#id_backup_name").closest(".form-group").show();
}

function showRestoreOptions() {
    $("#id_container").closest(".form-group").show();
    $("#id_backup_name").closest(".form-group").show();
    $("#id_restore_abs_path").closest(".form-group").show();
    $("#id_restore_from_host").closest(".form-group").show();
    $("#id_restore_from_date").closest(".form-group").show();
}

function showNovaOptions() {
    $("#id_mode").closest(".form-group").show();
    $("#id_nova_inst_id").closest(".form-group").show();
    $("#id_backup_name").closest(".form-group").show();
    $("#id_container").closest(".form-group").show();
    $("#id_nova_inst_id").closest(".form-group").show().addClass("required");
}

function showCinderOptions() {
    $("#id_mode").closest(".form-group").show();
    $("#id_cinder_vol_id").closest(".form-group").show();
    $("#id_backup_name").closest(".form-group").show();
    $("#id_container").closest(".form-group").show();
    $("#id_cinder_vol_id").closest(".form-group").show().addClass("required");
}


function showAdvancedConfigurationOptions() {
    hideEverything();
    showBackupOptions();
}

hideEverything();

$("#id_action").change(function() {
    // Update the inputs according freezer action

    if ($("#id_action").val() == 'backup') {
        hideEverything();
        showBackupOptions();
        hideAdvancedConfigurationOptions();
    }
    else if ($("#id_action").val() == 'restore') {
        hideEverything();
        showRestoreOptions();
        hideRestoreAdvancedConfigurationOptions();
    }
    else if ($("#id_action").val() == 'admin') {
        hideEverything();
        showAdminOptions();
    }
    else if ($("#id_action").val() == 'info') {
        hideEverything();
    }
    else  {
        hideEverything();
    }
});


$("#id_mode").change(function() {
    if ($("#id_action").val() == 'backup') {
        if ($("#id_mode").val() == 'fs') {
            hideEverything();
            showBackupOptions();
            showSnapshotOptions();
            hideAdvancedConfigurationOptions();
            $("#id_advanced_configuration").closest(".form-group").show();
        }
        else if ($("#id_mode").val() == 'mysql') {
            hideEverything();
            showBackupOptions();
            // showSnapshotOptions();
            hideAdvancedConfigurationOptions();
            $("#id_mysql_conf").closest(".form-group").show();
            $("#id_sql_server_conf").closest(".form-group").hide();
            $("#id_advanced_configuration").closest(".form-group").show();
        }
        else if ($("#id_mode").val() == 'mssql') {
            hideEverything();
            showBackupOptions();
            // showSnapshotOptions();
            hideAdvancedConfigurationOptions();
            $("#id_sql_server_conf").closest(".form-group").show();
            $("#id_mysql_conf").closest(".form-group").hide();
            $("#id_advanced_configuration").closest(".form-group").show();
        }
        else if ($("#id_mode").val() == 'mongo') {
            hideEverything();
            showBackupOptions();
            // showSnapshotOptions();
            hideAdvancedConfigurationOptions();
            $("#id_sql_server_conf").closest(".form-group").hide();
            $("#id_mysql_conf").closest(".form-group").hide();
            $("#id_advanced_configuration").closest(".form-group").show();
        }
        else if ($("#id_mode").val() == 'cinder') {
            hideEverything();
            showCinderOptions();
            $("#id_cinder_vol_id").closest(".form-group").show().addClass("required");
            $("#id_advanced_configuration").closest(".form-group").show();
        }
        else if ($("#id_mode").val() == 'nova') {
            hideEverything();
            showNovaOptions();
            $("#id_nova_inst_id").closest(".form-group").show().addClass("required");
            $("#id_advanced_configuration").closest(".form-group").show();
        }
        else {

        }
    }
});

