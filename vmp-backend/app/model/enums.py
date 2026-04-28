"""枚举定义"""
import enum


class UserRole(str, enum.Enum):
    """用户角色"""

    ADMIN = "admin"                      # 系统管理员
    SECURITY_EXPERT = "security_expert"  # 安全专家
    SECURITY_DIRECTOR = "security_director"  # 安全总监
    BIZ_OWNER = "biz_owner"              # 业务负责人
    READ_ONLY = "read_only"              # 只读用户


class VulnStatus(str, enum.Enum):
    """漏洞状态"""

    OPEN = "open"                        # 待处理
    IN_PROGRESS = "in_progress"          # 修复中
    PENDING_VERIFY = "pending_verify"    # 待验证
    FIXED = "fixed"                      # 已修复
    FALSE_POSITIVE = "false_positive"    # 误报
    ACCEPTED_RISK = "accepted_risk"      # 接受风险


class VulnSeverity(str, enum.Enum):
    """漏洞严重等级"""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class VulnSource(str, enum.Enum):
    """漏洞来源"""

    XRAY = "xray"            # 长亭洞态 X
    MANUAL = "manual"        # 手动录入
    PENTEST = "pentest"      # 渗透测试报告
    # 预留扩展
    # NESSUS = "nessus"
    # NSFOCUS = "nsfocus_ess"
    # TENABLE_SC = "tenable_sc"
    # TENABLE_IO = "tenable_io"
