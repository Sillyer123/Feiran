"""feiran/config.py 单元测试"""

import os
import pytest
from feiran.config import Settings, load_settings


class TestSettings:
    """Settings 模型测试"""

    def test_default_values(self):
        """UT-003: 使用默认值的可选配置"""
        os.environ["FEIRAN_UPSTREAM_BASE_URL"] = "https://api.example.com"
        
        settings = Settings.model_validate({
            "FEIRAN_UPSTREAM_BASE_URL": "https://api.example.com",
        })
        
        assert settings.upstream_base_url == "https://api.example.com"
        assert settings.enable_deidentify is True
        assert settings.enable_reidentify is True
        assert settings.mapping_ttl_seconds == 600
        assert settings.request_timeout_seconds == 60.0
        assert settings.placeholder_person_prefix == "@@P"
        assert settings.placeholder_org_prefix == "@@O"
        assert settings.placeholder_suffix == "@@"

    def test_custom_values(self):
        """UT-004: 自定义占位符前缀/后缀"""
        settings = Settings.model_validate({
            "FEIRAN_UPSTREAM_BASE_URL": "https://api.example.com",
            "FEIRAN_PLACEHOLDER_PERSON_PREFIX": "<<PERSON_",
            "FEIRAN_PLACEHOLDER_ORG_PREFIX": "<<ORG_",
            "FEIRAN_PLACEHOLDER_SUFFIX": ">>",
            "FEIRAN_MAPPING_TTL_SECONDS": 300,
        })
        
        assert settings.placeholder_person_prefix == "<<PERSON_"
        assert settings.placeholder_org_prefix == "<<ORG_"
        assert settings.placeholder_suffix == ">>"
        assert settings.mapping_ttl_seconds == 300

    def test_header_allowlist_default(self):
        """测试默认白名单"""
        settings = Settings.model_validate({
            "FEIRAN_UPSTREAM_BASE_URL": "https://api.example.com",
        })
        
        expected = "authorization,content-type,accept,user-agent"
        assert settings.header_allowlist == expected

    def test_header_blocklist_custom(self):
        """测试自定义黑名单"""
        settings = Settings.model_validate({
            "FEIRAN_UPSTREAM_BASE_URL": "https://api.example.com",
            "FEIRAN_HEADER_BLOCKLIST": "x-debug,x-trace",
        })
        
        assert settings.header_blocklist == "x-debug,x-trace"


class TestLoadSettings:
    """load_settings 函数测试"""

    def test_missing_required_env(self, monkeypatch):
        """UT-002: 缺少必填项"""
        # 确保环境变量被清除
        monkeypatch.delenv("FEIRAN_UPSTREAM_BASE_URL", raising=False)
        
        with pytest.raises(RuntimeError, match="Missing required env"):
            load_settings()

    def test_load_settings_success(self, monkeypatch):
        """UT-001: 正常加载所有配置项"""
        monkeypatch.setenv("FEIRAN_UPSTREAM_BASE_URL", "https://api.example.com")
        monkeypatch.setenv("FEIRAN_ENABLE_DEIDENTIFY", "false")
        monkeypatch.setenv("FEIRAN_MAPPING_TTL_SECONDS", "1200")
        
        settings = load_settings()
        
        assert settings.upstream_base_url == "https://api.example.com"
        assert settings.enable_deidentify is False
        assert settings.mapping_ttl_seconds == 1200

    def test_boolean_parses_correctly(self, monkeypatch):
        """布尔值正确解析"""
        monkeypatch.setenv("FEIRAN_UPSTREAM_BASE_URL", "https://api.example.com")
        monkeypatch.setenv("FEIRAN_ENABLE_REIDENTIFY", "false")
        
        settings = load_settings()
        
        assert settings.enable_reidentify is False

    def test_numeric_values(self, monkeypatch):
        """数值类型正确解析"""
        monkeypatch.setenv("FEIRAN_UPSTREAM_BASE_URL", "https://api.example.com")
        monkeypatch.setenv("FEIRAN_REQUEST_TIMEOUT_SECONDS", "30.5")
        monkeypatch.setenv("FEIRAN_MAPPING_TTL_SECONDS", "3600")
        
        settings = load_settings()
        
        assert settings.request_timeout_seconds == 30.5
        assert settings.mapping_ttl_seconds == 3600