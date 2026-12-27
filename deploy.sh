#!/bin/sh
# Deploy/update Hackmas Fly Watcher on its Sprite.
export PATH="$HOME/.fly/bin:$PATH"
fly sprites exec -o fitri-febrianti -s hackmas-agent -- sh -lc 'cd ~/hackmas-fly-watcher && git pull && pkill -f hackmas-fly-watcher/agent.py; echo pulled'
fly sprites services start -o fitri-febrianti -s hackmas-agent http
sleep 3
fly sprites exec -o fitri-febrianti -s hackmas-agent -- sh -lc 'curl -s -m 25 http://127.0.0.1:8080/api/brief'
echo
curl -s -m 25 https://hackmas-agent-can6j.sprites.app/health
echo
