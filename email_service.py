import smtplib
import base64
from email.mime.text import MIMEText
from email.header import Header
from config import EMAIL_CONFIG

class EmailService:
    def __init__(self):
        # 邮件配置
        self.email_host = EMAIL_CONFIG['smtp_server']
        self.email_port = EMAIL_CONFIG['smtp_port']
        self.email_use_ssl = EMAIL_CONFIG['use_ssl']
        self.email_host_user = EMAIL_CONFIG['username']
        self.email_host_password = EMAIL_CONFIG['password']
        self.email_from = EMAIL_CONFIG['from_email']
        self.email_use_tls = EMAIL_CONFIG['use_tls']
        self.from_name = EMAIL_CONFIG['from_name']
    
    def send_email(self, to_email: str, subject: str, content: str, content_type: str = 'html') -> bool:
        """发送邮件
        
        Args:
            to_email: 收件人邮箱
            subject: 邮件主题
            content: 邮件内容
            content_type: 内容类型，默认为html
            
        Returns:
            bool: 发送成功返回True，否则返回False
        """
        try:
            message = MIMEText(content, content_type, 'utf-8')
            # 修复 From 头部格式，符合 RFC5322、RFC2047、RFC822 标准
            # 将发件人名称编码为Base64格式以符合QQ邮箱要求
            encoded_name = base64.b64encode(self.from_name.encode('utf-8')).decode('ascii')
            message['From'] = f'=?utf-8?B?{encoded_name}?= <{self.email_from}>'
            message['To'] = Header(to_email, 'utf-8')
            message['Subject'] = Header(subject, 'utf-8')
            
            if self.email_use_tls:
                smtp = smtplib.SMTP(self.email_host, self.email_port)
                smtp.starttls()
            elif self.email_use_ssl:
                smtp = smtplib.SMTP_SSL(self.email_host, self.email_port)
            else:
                smtp = smtplib.SMTP(self.email_host, self.email_port)
                
            smtp.login(self.email_host_user, self.email_host_password)
            smtp.sendmail(self.email_from, [to_email], message.as_string())
            smtp.quit()
            return True
        except Exception as e:
            print(f"邮件发送失败: {str(e)}")
            return False
    
    def send_verification_code(self, to_email: str, code: str) -> bool:
        """发送验证码邮件
        
        Args:
            to_email: 收件人邮箱
            code: 验证码
            
        Returns:
            bool: 发送成功返回True，否则返回False
        """
        subject = f"""{self.from_name} - 邮箱验证码"""
        content = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #eee; border-radius: 5px;">
            <h2 style="color: #333;">{self.from_name} - 邮箱验证</h2>
            <p>您好，</p>
            <p>您正在注册或重置 {self.from_name} 账号，您的验证码是：</p>
            <div style="background-color: #f5f5f5; padding: 10px; text-align: center; font-size: 24px; font-weight: bold; letter-spacing: 5px; margin: 20px 0;">
                {code}
            </div>
            <p>验证码有效期为10分钟，请勿将验证码泄露给他人。</p>
            <p>如果您没有进行此操作，请忽略此邮件。</p>
            <p style="margin-top: 30px; color: #777; font-size: 12px;">此邮件由系统自动发送，请勿回复。</p>
        </div>
        """
        return self.send_email(to_email, subject, content)

# 全局邮件服务实例
email_service = EmailService()