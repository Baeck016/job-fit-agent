#!/bin/bash
# Runs once when the Mongo container is first created: loads /seed/*.json into the jobfit database.
set -e
for collection in profile skills jobs; do
  mongoimport --db jobfit --collection "$collection" --jsonArray --file "/seed/$collection.json"
done
