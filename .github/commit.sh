#!/bin/sh
# Commit what a log script added to data/. $1 is the file with its output, which becomes the commit message.
set -eu
git add data
git diff --cached --quiet && { echo "nothing new"; exit 0; }
git config user.name "kronbii"
git config user.email "145912020+Kronbii@users.noreply.github.com"
git commit -q -F "$1"
# Another log may push at the same moment: take its commit in and try again.
for try in 1 2 3; do
  git pull -q --rebase
  git push -q && exit 0
  sleep 5
done
exit 1
