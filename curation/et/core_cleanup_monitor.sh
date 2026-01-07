# Copyright (c) 2025 Bytedance Ltd. and/or its affiliates

#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at

#      http://www.apache.org/licenses/LICENSE-2.0

#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
#!/bin/bash




################################################################################
# Core Dump Cleanup Monitor
# Auto-cleans /data00/tiger/cores with detailed reporting
# 
# Usage:
#   screen -S core-cleanup -dm bash core_cleanup_monitor.sh
#   screen -r core-cleanup  # to view (Ctrl+A D to detach)
################################################################################

CORE_DIR="/data00/tiger/cores"
CHECK_INTERVAL=3600  # Check every CHECK_INTERVAL seconds
MAX_AGE_DAYS=1       # Delete files older than this
LOG_FILE="$HOME/core_cleanup.log"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

format_size() {
    local size=$1
    if [ $size -ge 1099511627776 ]; then
        echo "$(awk "BEGIN {printf \"%.2f\", $size/1099511627776}")TB"
    elif [ $size -ge 1073741824 ]; then
        echo "$(awk "BEGIN {printf \"%.2f\", $size/1073741824}")GB"
    elif [ $size -ge 1048576 ]; then
        echo "$(awk "BEGIN {printf \"%.2f\", $size/1048576}")MB"
    elif [ $size -ge 1024 ]; then
        echo "$(awk "BEGIN {printf \"%.2f\", $size/1024}")KB"
    else
        echo "${size}B"
    fi
}

log_msg() {
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "$1"
    echo "[$timestamp] $1" | sed 's/\x1b\[[0-9;]*m//g' >> "$LOG_FILE"
}

cleanup() {
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    
    if [ ! -d "$CORE_DIR" ]; then
        log_msg "${RED}✗ Directory $CORE_DIR not found!${NC}"
        return 1
    fi
    
    log_msg "\n${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    log_msg "${YELLOW}🔍 Cleanup Check: $timestamp${NC}"
    log_msg "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    
    # Count BEFORE
    local total_before=$(find "$CORE_DIR" -type f \( -name "core.*" -o -name "elf.*" \) 2>/dev/null | wc -l)
    local size_before=0
    if [ $total_before -gt 0 ]; then
        size_before=$(find "$CORE_DIR" -type f \( -name "core.*" -o -name "elf.*" \) -exec stat -f%z {} \; 2>/dev/null | awk '{sum+=$1} END {print sum+0}')
    fi
    
    log_msg "📊 Current: ${BLUE}$total_before${NC} files, ${BLUE}$(format_size $size_before)${NC}"
    
    # Find old files
    local old_cores=$(find "$CORE_DIR" -type f -name "core.*" -mtime +$MAX_AGE_DAYS 2>/dev/null | wc -l)
    local old_elfs=$(find "$CORE_DIR" -type f -name "elf.*" -mtime +$MAX_AGE_DAYS 2>/dev/null | wc -l)
    local old_count=$((old_cores + old_elfs))
    
    if [ $old_count -eq 0 ]; then
        log_msg "${GREEN}✓ No files older than $MAX_AGE_DAYS day(s)${NC}\n"
        return 0
    fi
    
    # Calculate size to delete
    local size_to_delete=0
    while IFS= read -r file; do
        [ -f "$file" ] && size_to_delete=$((size_to_delete + $(stat -f%z "$file" 2>/dev/null || echo 0)))
    done < <(find "$CORE_DIR" -type f \( -name "core.*" -o -name "elf.*" \) -mtime +$MAX_AGE_DAYS 2>/dev/null)
    
    log_msg "${YELLOW}🗑️  Cleaning: ${RED}$old_count${NC} files (${RED}$(format_size $size_to_delete)${NC})${NC}"
    
    # DELETE
    find "$CORE_DIR" -type f -name "core.*" -mtime +$MAX_AGE_DAYS -delete 2>/dev/null
    find "$CORE_DIR" -type f -name "elf.*" -mtime +$MAX_AGE_DAYS -delete 2>/dev/null
    
    # Count AFTER
    local total_after=$(find "$CORE_DIR" -type f \( -name "core.*" -o -name "elf.*" \) 2>/dev/null | wc -l)
    local size_after=0
    if [ $total_after -gt 0 ]; then
        size_after=$(find "$CORE_DIR" -type f \( -name "core.*" -o -name "elf.*" \) -exec stat -f%z {} \; 2>/dev/null | awk '{sum+=$1} END {print sum+0}')
    fi
    
    local deleted=$((total_before - total_after))
    local freed=$((size_before - size_after))
    
    log_msg "${GREEN}✓ Deleted: $deleted files, freed $(format_size $freed)${NC}"
    log_msg "📊 Remaining: ${BLUE}$total_after${NC} files, ${BLUE}$(format_size $size_after)${NC}\n"
}

# Main
clear
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}  Core Dump Cleanup Monitor${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
log_msg ""
log_msg "${GREEN}✓ Monitor started${NC}"
log_msg "   Dir: ${BLUE}$CORE_DIR${NC}"
log_msg "   Interval: ${BLUE}$((CHECK_INTERVAL/60))${NC} min"
log_msg "   Max age: ${BLUE}$MAX_AGE_DAYS${NC} day"
log_msg "   Log: ${BLUE}$LOG_FILE${NC}"
log_msg "   PID: ${BLUE}$$${NC}"
log_msg ""

cleanup

while true; do
    log_msg "${BLUE}⏳ Next check in $((CHECK_INTERVAL/60)) minutes...${NC}\n"
    sleep $CHECK_INTERVAL
    cleanup
done

