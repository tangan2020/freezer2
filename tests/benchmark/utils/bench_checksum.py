# (C) Copyright 2016 Hewlett Packard Enterprise Development Company LP
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

from __future__ import print_function
from freezer.utils.checksum import CheckSum
import sys
from tabulate import tabulate
from time import time

def exechash(blocksize):
    t0 = time()
    CheckSum(bigfile,blocksize=blocksize).compute()
    t1 = time()
    return t1 - t0


bigfile='/home/ubuntu/archive.tar'
filesize='500mb'

tests = {"100b": 100, "1kb":1024, "10kb":10240,"100kb":102400,"1mb":1048576,
         "10mb":10485760,"64mb":67108864,"100mb":104857600}

results = {"100b": [], "1kb":[], "10kb":[],"100kb":[],"1mb":[],
           "10mb":[],"64mb":[],"100mb":[]}

stats = {"100b": [], "1kb":[], "10kb":[],"100kb":[],"1mb":[],
           "10mb":[],"64mb":[],"100mb":[]}

final_tab = [["blocksize", "average", "best exec", "worst exec"]]

exec_times = 10 

def test_per_blocksize():
    for i in range(exec_times):
        print("%i / %i"%((i+1),exec_times))
        for key, value in tests.iteritems():
            previous = results[key]
            exectime = exechash(value)
            print("%s - %s"%(key,exectime),end='; ')
            previous.append(exectime)
        print(" ")

def test_blocksize_loop():
    for key, value in tests.iteritems():
        print(key)
        best = 10000000000
        worst = 0
        average = 0
        for i in range(exec_times):
            exectime = exechash(value)
            if exectime < best:
                best = exectime
            if exectime > worst:
                worst = exectime
            average = average+exectime
            block_result = [key, (average/(i+1)), best, worst]
            print(block_result)
        average = average/exec_times
        block_result = [key, average, best, worst]
        final_tab.append(block_result)


def format_results():
    print("-----------------------")
    print("For %s file checksummed %s times :"%(filesize,exec_times))
    #print("blocksize\taverage(s)\tbest exec\tworse exec:")
    #for key,value in results.iteritems():
    #    print("%s\t\t%s\t%s\t%s"%(key, 
    #        str(sum(value)/len(value)),str(min(value)),str(max(value))))

if __name__ == '__main__':
    print(sys.argv)
    if len(sys.argv) == 3:
        bigfile=sys.argv[1]
        filesize=sys.argv[2]
    #test_per_blocksize()
    #print(results)
    test_blocksize_loop()
    format_results()
    print(tabulate(final_tab))
