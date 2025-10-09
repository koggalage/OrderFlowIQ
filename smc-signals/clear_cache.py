#!/usr/bin/env python3
"""
Clear cache files
"""

import json
from pathlib import Path

def clear_cache_files():
    """Clear all cache files"""
    cache_files = [
        'signal_cache.json', 
        '../signal_cache.json', 
        'run_logs.json', 
        '../run_logs.json'
    ]
    
    for cache_file in cache_files:
        cache_path = Path(cache_file)
        if cache_path.exists():
            try:
                # Read current data to see size
                with open(cache_path, 'r') as f:
                    data = json.load(f)
                
                size = len(data) if isinstance(data, (dict, list)) else "unknown"
                print(f"Found cache file: {cache_file} with {size} entries")
                
                # Clear the cache by writing empty structure
                if isinstance(data, dict):
                    with open(cache_path, 'w') as f:
                        json.dump({}, f)
                elif isinstance(data, list):
                    with open(cache_path, 'w') as f:
                        json.dump([], f)
                        
                print(f"✅ Cleared cache file: {cache_file}")
                
            except Exception as e:
                print(f"❌ Error clearing {cache_file}: {e}")
        else:
            print(f"Cache file not found: {cache_file}")
    
    print("🎯 Cache cleanup complete!")

if __name__ == "__main__":
    clear_cache_files()