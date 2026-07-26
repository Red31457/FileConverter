import hashlib
import json
import os
from typing import Any, Dict, Optional, Tuple
from pathlib import Path

# simple file-based caching layer
# for when you dont want to re-parse the same file 10 times lol

class CacheKey:
    """represents a cache key"""
    def __init__(self, file_path: str, file_hash: str = None):
        self.file_path = file_path
        self.file_hash = file_hash or self._compute_hash(file_path)

    @staticmethod
    def _compute_hash(file_path: str) -> str:
        """compute hash of file"""
        if not os.path.exists(file_path):
            return "nonexistent"
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except:
            return "error"

    def __hash__(self):
        return hash((self.file_path, self.file_hash))

    def __eq__(self, other):
        if not isinstance(other, CacheKey):
            return False
        return self.file_path == other.file_path and self.file_hash == other.file_hash

    def __repr__(self):
        return f"CacheKey({self.file_path[:20]}..., {self.file_hash[:8]}...)"


class Cache:
    """simple in-memory cache"""
    def __init__(self, max_size: int = 100):
        self.cache: Dict[CacheKey, Any] = {}
        self.max_size = max_size
        self.hits = 0
        self.misses = 0
        self._access_order = []  # for LRU eviction

    def get(self, key: CacheKey) -> Optional[Any]:
        """get value from cache"""
        if key in self.cache:
            self.hits += 1
            # move to end for LRU
            if key in self._access_order:
                self._access_order.remove(key)
            self._access_order.append(key)
            return self.cache[key]
        self.misses += 1
        return None

    def put(self, key: CacheKey, value: Any):
        """put value in cache"""
        if len(self.cache) >= self.max_size:
            # evict least recently used
            if self._access_order:
                oldest_key = self._access_order.pop(0)
                del self.cache[oldest_key]

        self.cache[key] = value
        if key in self._access_order:
            self._access_order.remove(key)
        self._access_order.append(key)

    def clear(self):
        """clear cache"""
        self.cache.clear()
        self._access_order.clear()
        self.hits = 0
        self.misses = 0

    def get_stats(self) -> Dict[str, Any]:
        """get cache statistics"""
        total = self.hits + self.misses
        hit_rate = self.hits / total if total > 0 else 0
        return {
            'size': len(self.cache),
            'max_size': self.max_size,
            'hits': self.hits,
            'misses': self.misses,
            'hit_rate': round(hit_rate, 2),
            'total_requests': total
        }


class FileCache:
    """file-based persistent cache"""
    def __init__(self, cache_dir: str = './.dataconv_cache'):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _get_cache_path(self, key: CacheKey) -> str:
        """get file path for cache entry"""
        cache_name = f"{key.file_hash}.json"
        return os.path.join(self.cache_dir, cache_name)

    def get(self, key: CacheKey) -> Optional[Any]:
        """get value from file cache"""
        cache_path = self._get_cache_path(key)
        if not os.path.exists(cache_path):
            return None

        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            # corrupted cache, delete it
            try:
                os.remove(cache_path)
            except:
                pass
            return None

    def put(self, key: CacheKey, value: Any):
        """put value in file cache"""
        # TODO: handle non-JSON-serializable types
        cache_path = self._get_cache_path(key)
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(value, f, indent=2)
        except:
            # couldnt serialize, skip caching
            pass

    def clear(self):
        """clear all cache files"""
        import shutil
        if os.path.exists(self.cache_dir):
            shutil.rmtree(self.cache_dir)
        os.makedirs(self.cache_dir, exist_ok=True)

    def get_cache_size(self) -> int:
        """get total size of cache directory in bytes"""
        total = 0
        for file in os.listdir(self.cache_dir):
            file_path = os.path.join(self.cache_dir, file)
            if os.path.isfile(file_path):
                total += os.path.getsize(file_path)
        return total


class CacheManager:
    """manages both memory and file caching"""
    def __init__(self, enable_memory: bool = True, enable_file: bool = False, cache_dir: str = None):
        self.memory_cache: Optional[Cache] = Cache(max_size=100) if enable_memory else None
        self.file_cache: Optional[FileCache] = FileCache(cache_dir or './.dataconv_cache') if enable_file else None

    def get(self, key: CacheKey) -> Optional[Any]:
        """get from cache (tries memory first, then file)"""
        if self.memory_cache:
            result = self.memory_cache.get(key)
            if result is not None:
                return result

        if self.file_cache:
            result = self.file_cache.get(key)
            if result is not None and self.memory_cache:
                self.memory_cache.put(key, result)  # populate memory cache
            return result

        return None

    def put(self, key: CacheKey, value: Any):
        """put in cache (both memory and file)"""
        if self.memory_cache:
            self.memory_cache.put(key, value)
        if self.file_cache:
            self.file_cache.put(key, value)

    def clear(self):
        """clear all caches"""
        if self.memory_cache:
            self.memory_cache.clear()
        if self.file_cache:
            self.file_cache.clear()

    def get_stats(self) -> Dict[str, Any]:
        """get cache statistics"""
        stats = {}
        if self.memory_cache:
            stats['memory'] = self.memory_cache.get_stats()
        if self.file_cache:
            stats['file_cache_size_kb'] = round(self.file_cache.get_cache_size() / 1024, 2)
        return stats


# global cache instance
_global_cache_manager: Optional[CacheManager] = None

def get_cache_manager() -> CacheManager:
    """get global cache manager"""
    global _global_cache_manager
    if _global_cache_manager is None:
        _global_cache_manager = CacheManager(enable_memory=True, enable_file=False)
    return _global_cache_manager

def enable_file_caching(cache_dir: str = './.dataconv_cache'):
    """enable file-based caching"""
    global _global_cache_manager
    if _global_cache_manager is None:
        _global_cache_manager = CacheManager(enable_memory=True, enable_file=True, cache_dir=cache_dir)
    else:
        _global_cache_manager.file_cache = FileCache(cache_dir)

def disable_caching():
    """disable all caching"""
    global _global_cache_manager
    if _global_cache_manager:
        _global_cache_manager.clear()
        _global_cache_manager = CacheManager(enable_memory=False, enable_file=False)
