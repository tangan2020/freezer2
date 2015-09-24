import unittest
from freezer import tar


class TestTarCommandBuilder(unittest.TestCase):

    def setUp(self):
        self.builder = tar.TarCommandBuilder(".", "gzip", False)

    def test_build(self):
        self.assertEquals(
            self.builder.build().split(' ', 1)[1],
            "--create -z --warning=none --no-check-device "
            "--one-file-system --preserve-permissions "
            "--same-owner --seek --ignore-failed-read .")

    def test_build_listed(self):
        self.builder.set_listed_incremental("listed-file.tar")
        self.assertEquals(
            self.builder.build().split(' ', 1)[1],
            "--create -z --warning=none --no-check-device "
            "--one-file-system --preserve-permissions --same-owner --seek "
            "--ignore-failed-read --listed-incremental=listed-file.tar .")

    def test_build_every_arg(self):
        self.builder.set_listed_incremental("listed-file.tar")
        self.builder.set_encryption("encrypt_pass_file")
        self.builder.set_dereference("hard")
        self.builder.set_exclude("excluded_files")
        commands = self.builder.build().split('|', 1)
        tar_command = commands[0].split(' ', 1)[1]
        ssl_command = commands[1].split(' ', 2)[2]
        self.assertEquals(
            tar_command,
            "--create -z --warning=none --no-check-device "
            "--one-file-system --preserve-permissions --same-owner "
            "--seek --ignore-failed-read --hard-dereference "
            "--listed-incremental=listed-file.tar "
            "--exclude=\"excluded_files\" . ")
        self.assertEquals(
            ssl_command, "enc -aes-256-cfb -pass file:encrypt_pass_file")

class TestTarCommandRestoreBuilder(unittest.TestCase):
    def setUp(self):
        self.builder = tar.TarCommandRestoreBuilder("restore_path", "gzip",
                                                    False)

    def test(self):
        self.assertEquals(
            self.builder.build().split(' ', 1)[1],
            "-z --incremental --extract --unlink-first --ignore-zeros "
            "--warning=none --overwrite --directory restore_path")
