#!/bin/bash
# Monitor NIC Asia Bank Scraping Progress

echo "🔍 Monitoring NIC Asia Bank Scraping..."
echo "Press Ctrl+C to stop monitoring"
echo ""

while true; do
    clear
    echo "═══════════════════════════════════════════════════════════"
    echo "           NIC ASIA BANK SCRAPING MONITOR"
    echo "═══════════════════════════════════════════════════════════"
    echo ""
    
    # Get log details
    response=$(curl -s http://localhost:8000/api/scraping/v2/logs/detail/1)
    
    # Parse JSON
    status=$(echo $response | python3 -c "import sys, json; print(json.load(sys.stdin).get('status', 'unknown'))")
    pages_scraped=$(echo $response | python3 -c "import sys, json; print(json.load(sys.stdin).get('pages_scraped', 0))")
    pages_indexed=$(echo $response | python3 -c "import sys, json; print(json.load(sys.stdin).get('pages_indexed', 0))")
    pages_failed=$(echo $response | python3 -c "import sys, json; print(json.load(sys.stdin).get('pages_failed', 0))")
    started_at=$(echo $response | python3 -c "import sys, json; print(json.load(sys.stdin).get('started_at', 'N/A'))")
    
    # Display status
    echo "📊 Status: $status"
    echo ""
    echo "📄 Pages Scraped:  $pages_scraped"
    echo "📝 Pages Indexed:  $pages_indexed"
    echo "❌ Pages Failed:   $pages_failed"
    echo ""
    echo "⏰ Started At: $started_at"
    echo ""
    
    # Progress bar
    if [ "$pages_scraped" -gt 0 ]; then
        echo "Progress:"
        printf "["
        for i in $(seq 1 $((pages_scraped / 5))); do printf "█"; done
        printf "] $pages_scraped pages\n"
    fi
    
    echo ""
    echo "═══════════════════════════════════════════════════════════"
    
    # Check if completed
    if [ "$status" = "completed" ]; then
        echo ""
        echo "✅ SCRAPING COMPLETED!"
        duration=$(echo $response | python3 -c "import sys, json; print(json.load(sys.stdin).get('duration_minutes', 'N/A'))")
        echo "⏱️  Duration: $duration minutes"
        break
    elif [ "$status" = "failed" ]; then
        echo ""
        echo "❌ SCRAPING FAILED!"
        error=$(echo $response | python3 -c "import sys, json; print(json.load(sys.stdin).get('error_message', 'Unknown error'))")
        echo "Error: $error"
        break
    fi
    
    echo "Next update in 10 seconds..."
    sleep 10
done
