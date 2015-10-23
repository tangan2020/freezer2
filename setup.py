#(c) Copyright 2014,2015 Hewlett-Packard Development Company, L.P.
#
#Licensed under the Apache License, Version 2.0 (the "License");
#you may not use this file except in compliance with the License.
#You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
#Unless required by applicable law or agreed to in writing, software
#distributed under the License is distributed on an "AS IS" BASIS,
#WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#See the License for the specific language governing permissions and
#limitations under the License.

from setuptools import setup
import sys
import subprocess

# all this Machinery unfortunately is needed to support win32 platform
install_requires = ''
if sys.platform.startswith('linux'):
    install_requires = 'pep3143daemon'
elif sys.platform.startswith('win32'):
    install_requires = 'pywin32'

print install_requires
subprocess.call(['easy_install', 'pip'])
subprocess.call(['pip', 'install', install_requires])

setup(
    setup_requires='pbr',
    pbr=True
)

