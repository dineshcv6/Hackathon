#!/usr/bin/env bash
BASE=http://localhost:8000
echo "Calling /run_full_flow (1-3 minutes)..."
curl -s -X POST $BASE/run_full_flow \
     -H "Content-Type: application/json" \
     -d '{
       "avd_name": "test_avd",
       "apk_url": "https://f-droid.org/F-Droid.apk",
       "package_name": "org.fdroid.fdroid"
     }' | jq .
echo ""
echo "Screenshot: /tmp/full_flow_test_avd.png"
