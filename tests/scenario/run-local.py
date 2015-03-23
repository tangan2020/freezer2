#!/usr/bin/python

import os
import sys
import logging
from unittest import TestLoader, TextTestRunner, TestSuite
from backup_scenario import BackupScenarioFS

SWIFT_CONF = 'swiftrc'

def load_swift_env(fname):
    file_lines = open(fname, 'r').readlines()
    for line in file_lines:
        if ' ' not in line.strip():
            continue
        (cmd, line) = line.split()
        line = line.strip()
        if cmd.strip().lower() == 'unset':
            os.environ.pop(line, None)
        elif '=' in line:
            (key, val) = line.split('=')
            os.environ[key.strip()] = val.strip()

if __name__ == "__main__":
    load_swift_env(SWIFT_CONF)
    logging.disable(logging.CRITICAL)
    os.system('./vagrant-scripts/create-lvm.sh 1')
    loader = TestLoader()
    suite = TestSuite(
        loader.loadTestsFromTestCase(BackupScenarioFS),
        )
    runner = TextTestRunner(verbosity = 2)
    runner.run(suite)
