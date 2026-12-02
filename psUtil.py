import secrets
import string
from pathlib import Path
from datetime import datetime
import os


class psUtil():
    def __init__(self):
        self.db_file_path = self._get_db_path()
    
    @classmethod
    def _get_db_path(cls):
        """返回密码记录文件的路径，位于用户的 Documents 目录下，文件名为 psUtil.db"""
        home = Path.home()
        docs = home / "Documents"
        # 如果 Documents 目录不存在，退回到 home
        if not docs.exists():
            docs = home
        return docs / "psUtil.db"
    
    @classmethod
    def generate_secure_password(cls, length=12):
        """
        生成包含大写字母、小写字母、数字和@符号的强密码
        
        参数:
            length (int): 密码长度, 默认为12, 最小长度为8
        
        返回:
            str: 生成的随机密码
        """
        if length < 8:
            raise ValueError("密码长度不能少于8位")
        
        # 定义字符集
        uppercase_letters = string.ascii_uppercase  # 大写字母
        lowercase_letters = string.ascii_lowercase  # 小写字母
        digits = string.digits  # 数字
        symbols = "@"  # 特殊符号仅使用@符号 [5](@ref)
        
        # 组合所有字符
        all_chars = uppercase_letters + lowercase_letters + digits + symbols
        
        # 确保密码包含至少一个大写字母、一个小写字母、一个数字和一个@符号
        password = [
            secrets.choice(uppercase_letters),
            secrets.choice(lowercase_letters),
            secrets.choice(digits),
            secrets.choice(symbols)
        ]
        
        # 填充剩余长度的随机字符
        for _ in range(length - 4):
            password.append(secrets.choice(all_chars))
        
        # 打乱字符顺序以增强随机性
        secrets.SystemRandom().shuffle(password)
        
        return ''.join(password)

    def record_password(self, server_name: str, password: str):
        """将一条记录追加到 psUtil.db。

        格式: 服务器名称,密码,YYYY-MM-DD HH:MM:SS\n
        返回写入的记录字符串。
        """
        date_time = datetime.now()
        ts = date_time.strftime('%Y-%m-%d %H:%M:%S')
        record = f"{server_name},{password},{ts}\n"
        self.db_file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.db_file_path, 'a', encoding='utf-8') as f:
            f.write(record)
        return record

    def get_password(self, server_name: str = None) -> str:
        """读取 psUtil.db 中的指定server的最新密码。

        返回password字符串, 否则为""
        """
        last_password = ""
        if not self.db_file_path.exists():
            return last_password

        if server_name is None:
            return last_password

        # 读取文件，找到最后一条匹配 server_name 的记录
        with open(self.db_file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.rstrip('\n')
                if not line:
                    continue
                parts = line.split(',', 2)
                if len(parts) == 3 and parts[0] == server_name:
                    last_password = parts[1]
        return last_password

    def get_servers(self):
        """返回数据库中出现过的服务器名称列表（去重并按字母排序）。"""
        servers = set()
        if not self.db_file_path.exists():
            return []

        with open(self.db_file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(',', 2)
                if len(parts) >= 1:
                    servers.add(parts[0])
        return sorted(servers)

    def server_exists(self, server_name: str) -> bool:
        """判断数据库中是否已有该服务器的记录。"""
        if not self.db_file_path.exists():
            return False

        with open(self.db_file_path, 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.rstrip('\n').split(',', 2)
                if len(parts) == 3 and parts[0] == server_name:
                    return True
        return False

    def clear_server_records(self, server_name: str):
        """删除指定服务器的所有记录。"""
        if not self.db_file_path.exists():
            return
        lines = []
        with open(self.db_file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.rstrip('\n')
                if not line:
                    continue
                lines.append(line)

        kept = []
        deleted_count = 0
        for line in lines:
            parts = line.split(',', 2)
            if len(parts) == 3 and parts[0] == server_name:
                deleted_count += 1
            else:
                kept.append(line)

        with open(self.db_file_path, 'w', encoding='utf-8') as f:
            for line in kept:
                f.write(line + '\n')

        return deleted_count

# 示例使用
if __name__ == "__main__":
    psUtil_instance = psUtil()
    server_name = "test_server"
    
    # 生成默认长度的密码
    pw = psUtil_instance.generate_secure_password()
    print("12位密码:", pw)

    # 示例: 将生成的密码记录到用户 Documents/psUtil.db
    rec = psUtil_instance.record_password(server_name, pw)
    print("已记录:", rec.strip())

    # 读取并显示所有记录（最多显示最近5条）
    tsServer_ps = psUtil_instance.get_password(server_name)
    print(f"{server_name} password: {tsServer_ps}")
    