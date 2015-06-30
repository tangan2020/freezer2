class Validator:

    @staticmethod
    def validate(conf):
        if conf.no_incremental and (conf.max_level or conf.always_level):
            raise Exception(
                'no-incremental option is not compatible '
                'with backup level options')

        if conf.restore_abs_path and not conf.action == "restore":
            raise Exception('Reesore abs path with {0} action'
                            .format(conf.action))
