#!/bin/bash

TEST_FILES=$(ls -1 *scenario*.py | sort)
CREDS_FILE=~/wcreds.sh

if [ -e $CREDS_FILE ]; then
    source $CREDS_FILE;
else
    echo "Swift credentials file missing: $CREDS_FILE"
    exit 1;
fi

for file in $TEST_FILES; do
    python $file || exit 1;
done

exit 0;
