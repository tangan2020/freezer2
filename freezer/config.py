# (c) Copyright 2014,2015 Hewlett-Packard Development Company, L.P.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from freezer import utils

try:
    import configparser
except ImportError:
    import ConfigParser as configparser
import logging
import os
import re

class Config:

    @staticmethod
    def parse(config_path):
        if config_path:
            if not os.path.exists(config_path):
                logging.error("[*] Critical Error: Configuration file {0} not"
                              " found".format(config_path))
                raise Exception("Configuration file {0} not found !".format(
                    config_path))
        config = configparser.SafeConfigParser()
        config.read([config_path])
        sections = config.sections()
        storages = []
        default_options = {}
        for section in sections:
            dict = {}
            for option in config.options(section):
                option_value = config.get(section, option)
                if option_value in ('False', 'None'):
                    option_value = False
                dict[option] = option_value
            if section.startswith("storage:"):
                storages.append(dict)
            else:
                default_options.update(dict)
        return Config(default_options, storages)

    def __init__(self, default, storages):
        """
        :param default:
        :type default: dict
        :param storages:
        :type storages: list[dict]
        :return:
        """
        self.default = default
        self.storages = storages


EXPORT = re.compile(r"^\s*export\s+([^=^#^\s]+)\s*=\s*([^#^\n]*)\s*$",
                    re.MULTILINE)

INI = re.compile(r"^\s*([^=#\s]+)\s*=[\t]*([^#\n]*)\s*$")

def osrc_parse(path):
    """
    :param path:
    :type path: str
    :return:
    """
    with open(path, 'r') as f:
        lines = f.readlines()
    return find_all(EXPORT, lines)

def ini_parse(path):
    """
    :param path:
    :type path: str
    :return:
    """
    try:
        parser = configparser.ConfigParser()
        parser.read(path)
        return dict(parser.items('default'))
    except Exception as e:
        try:
            with open(path, 'r') as f:
                lines = f.readlines()
            conf = find_all(INI, lines)
            logging.warning("Using non-INI files for database configuration"
                            "file is deprecated. Falling back to Regex.")
            logging.warning("INI parser error was: {}".format(str(e)))
            return conf
        except Exception:
            logging.warning("Couldn't parse non-INI config file using Regex")
            raise

def find_all(regex, lines):
    regexed_lines = [regex.findall(line) for line in lines]
    cleaned = [(i[0][0].strip(), utils.dequote(i[0][1].strip())) for
               i in regexed_lines if i != []]
    return dict(cleaned)
