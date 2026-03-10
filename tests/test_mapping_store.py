"""feiran/mapping_store.py 单元测试"""

import time
import pytest
from feiran.mapping_store import InMemoryMappingStore, MappingEntry


class TestInMemoryMappingStore:
    """InMemoryMappingStore 测试"""

    @pytest.fixture
    def store(self):
        """创建 TTL 为 1 秒的 store 用于测试过期"""
        return InMemoryMappingStore(ttl_seconds=1)

    @pytest.fixture
    def store_long_ttl(self):
        """创建长 TTL 的 store"""
        return InMemoryMappingStore(ttl_seconds=600)

    def test_set_and_get(self, store_long_ttl):
        """UT-005: 存入映射并根据 request_id 取出"""
        entries = [
            MappingEntry(placeholder="@@P001@@", original="张三", entity_type="PERSON"),
            MappingEntry(placeholder="@@O001@@", original="阿里巴巴", entity_type="ORG"),
        ]
        
        store_long_ttl.set("req-123", entries)
        result = store_long_ttl.get("req-123")
        
        assert result is not None
        assert len(result) == 2
        assert result[0].original == "张三"
        assert result[1].original == "阿里巴巴"

    def test_get_nonexistent(self, store_long_ttl):
        """UT-006: 获取不存在的 request_id"""
        result = store_long_ttl.get("nonexistent-id")
        assert result is None

    def test_ttl_expiry(self, store):
        """UT-007: TTL 过期后获取"""
        entries = [MappingEntry(placeholder="@@P001@@", original="李四", entity_type="PERSON")]
        
        store.set("req-456", entries)
        
        # 等待 TTL 过期
        time.sleep(1.1)
        
        result = store.get("req-456")
        assert result is None

    def test_cleanup(self, store):
        """UT-008: cleanup 方法清理过期数据"""
        entries = [MappingEntry(placeholder="@@P001@@", original="王五", entity_type="PERSON")]
        
        store.set("req-1", entries)
        store.set("req-2", entries)
        
        # 等待过期
        time.sleep(1.1)
        
        cleaned = store.cleanup()
        
        assert cleaned == 2
        assert store.get("req-1") is None
        assert store.get("req-2") is None

    def test_cleanup_no_expiry(self, store_long_ttl):
        """无过期数据时 cleanup 返回 0"""
        entries = [MappingEntry(placeholder="@@P001@@", original="赵六", entity_type="PERSON")]
        
        store_long_ttl.set("req-1", entries)
        cleaned = store_long_ttl.cleanup()
        
        assert cleaned == 0

    def test_overwrite_same_request_id(self, store_long_ttl):
        """UT-009: 相同 request_id 多次 set"""
        entries1 = [MappingEntry(placeholder="@@P001@@", original="孙七", entity_type="PERSON")]
        entries2 = [MappingEntry(placeholder="@@P001@@", original="周八", entity_type="PERSON")]
        
        store_long_ttl.set("req-same", entries1)
        store_long_ttl.set("req-same", entries2)
        
        result = store_long_ttl.get("req-same")
        
        # 应该是最新的值
        assert result[0].original == "周八"

    def test_multiple_entries_per_request(self, store_long_ttl):
        """一个 request_id 对应多个映射"""
        entries = [
            MappingEntry(placeholder="@@P001@@", original="钱九", entity_type="PERSON"),
            MappingEntry(placeholder="@@P002@@", original="郑十", entity_type="PERSON"),
            MappingEntry(placeholder="@@O001@@", original="腾讯", entity_type="ORG"),
        ]
        
        store_long_ttl.set("req-multi", entries)
        result = store_long_ttl.get("req-multi")
        
        assert len(result) == 3
        # 验证顺序保持
        assert [e.original for e in result] == ["钱九", "郑十", "腾讯"]

    def test_empty_entries(self, store_long_ttl):
        """存储空列表"""
        store_long_ttl.set("req-empty", [])
        result = store_long_ttl.get("req-empty")
        
        assert result == []


class TestMappingEntry:
    """MappingEntry 数据类测试"""

    def test_create_entry(self):
        """创建映射条目"""
        entry = MappingEntry(
            placeholder="@@P001@@",
            original="测试人名",
            entity_type="PERSON"
        )
        
        assert entry.placeholder == "@@P001@@"
        assert entry.original == "测试人名"
        assert entry.entity_type == "PERSON"

    def test_entity_type_org(self):
        """组织类型"""
        entry = MappingEntry(
            placeholder="@@O001@@",
            original="测试公司",
            entity_type="ORG"
        )
        
        assert entry.entity_type == "ORG"