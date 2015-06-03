$("#id_continuous").click(function() {
    if ($("#id_continuous").is(":checked")) {
        $("#id_interval").closest(".form-group").hide();
    }
    else {
        $("#id_interval").closest(".form-group").show();
    }
});
