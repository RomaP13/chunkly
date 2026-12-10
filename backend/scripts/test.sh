#!/usr/bin/env bash

set -e
set -x

ENVIRONMENT=test pytest tests/
