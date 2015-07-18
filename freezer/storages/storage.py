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
"""


class AbstractStorage(object):

    def upload_manifest(self, name, meta_dict):
        """
        Manifest can be different for different types of storage.

        Each storage should have idea how to work with data.

        For example:
            Swift can create an empty file with metainformation or can
            create file with json (For example amount of information exceeds
            256 bytes (limit for metadata in Swift).

            FileSystem can create a file with information about descriptions,
            authors and etc.

            Amazon S3 can keep this information in its own manner.

        :param name: Name of manifest file
        :type name: str
        :param meta_dict: Dict with metainformation
        :type meta_dict: dict
        :return:
        """
        raise NotImplementedError("Should have implemented this")

    def upload_chunk(self, content, path):
        raise NotImplementedError("Should have implemented this")

    def prepare(self):
        raise NotImplementedError("Should have implemented this")

    def ready(self):
        raise NotImplementedError("Should have implemented this")
