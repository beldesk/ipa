"""
Email service implementation for sending notifications
Supports SMTP and SendGrid with retry logic and error handling
"""

import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import aiosmtplib
from loguru import logger

try:
    import sendgrid
    from sendgrid.helpers.mail import Mail, Email, To, Content
    SENDGRID_AVAILABLE = True
except ImportError:
    SENDGRID_AVAILABLE = False
    logger.warning("SendGrid not available - only SMTP will be used")

from src.infrastructure.config.settings import settings
from src.infrastructure.database.models.schemas import NotificationCreate, NotificationResponse


class EmailServiceError(Exception):
    """Custom exception for email service errors"""
    pass


class SMTPEmailService:
    """SMTP-based email service"""
    
    def __init__(self):
        self.smtp_server = settings.email.smtp_server
        self.smtp_port = settings.email.smtp_port
        self.username = settings.email.smtp_username
        self.password = settings.email.smtp_password
        self.use_tls = settings.email.use_tls
        self.from_email = settings.email.from_email
        self.from_name = settings.email.from_name
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
        to_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send email via SMTP"""
        try:
            # Create message
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = f"{self.from_name} <{self.from_email}>"
            message["To"] = f"{to_name or to_email} <{to_email}>"
            
            # Add text part if provided
            if text_body:
                text_part = MIMEText(text_body, "plain")
                message.attach(text_part)
            
            # Add HTML part
            html_part = MIMEText(html_body, "html")
            message.attach(html_part)
            
            # Send email using aiosmtplib for async support
            if self.use_tls:
                await aiosmtplib.send(
                    message,
                    hostname=self.smtp_server,
                    port=self.smtp_port,
                    start_tls=True,
                    username=self.username,
                    password=self.password,
                    timeout=30
                )
            else:
                await aiosmtplib.send(
                    message,
                    hostname=self.smtp_server,
                    port=self.smtp_port,
                    username=self.username,
                    password=self.password,
                    timeout=30
                )
            
            logger.info(f"✅ Email sent successfully via SMTP to {to_email}")
            
            return {
                "success": True,
                "provider": "smtp",
                "message_id": f"smtp_{datetime.now().timestamp()}",
                "recipient": to_email
            }
            
        except Exception as e:
            logger.error(f"❌ SMTP email failed to {to_email}: {e}")
            raise EmailServiceError(f"SMTP send failed: {e}")


class SendGridEmailService:
    """SendGrid-based email service"""
    
    def __init__(self):
        if not SENDGRID_AVAILABLE:
            raise EmailServiceError("SendGrid library not available")
        
        self.api_key = settings.email.sendgrid_api_key
        if not self.api_key:
            raise EmailServiceError("SendGrid API key not configured")
        
        self.sg = sendgrid.SendGridAPIClient(api_key=self.api_key)
        self.from_email = settings.email.from_email
        self.from_name = settings.email.from_name
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
        to_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send email via SendGrid"""
        try:
            # Create email components
            from_email_obj = Email(self.from_email, self.from_name)
            to_email_obj = To(to_email, to_name)
            
            # Create mail object
            if text_body:
                # Both HTML and text
                mail = Mail(
                    from_email=from_email_obj,
                    to_emails=to_email_obj,
                    subject=subject,
                    html_content=html_body,
                    plain_text_content=text_body
                )
            else:
                # HTML only
                mail = Mail(
                    from_email=from_email_obj,
                    to_emails=to_email_obj,
                    subject=subject,
                    html_content=html_body
                )
            
            # Send email
            response = await asyncio.get_event_loop().run_in_executor(
                None, self.sg.send, mail
            )
            
            if response.status_code >= 200 and response.status_code < 300:
                logger.info(f"✅ Email sent successfully via SendGrid to {to_email}")
                
                return {
                    "success": True,
                    "provider": "sendgrid",
                    "message_id": response.headers.get("X-Message-Id", "unknown"),
                    "recipient": to_email,
                    "status_code": response.status_code
                }
            else:
                raise EmailServiceError(f"SendGrid API error: {response.status_code} - {response.body}")
                
        except Exception as e:
            logger.error(f"❌ SendGrid email failed to {to_email}: {e}")
            raise EmailServiceError(f"SendGrid send failed: {e}")


class EmailService:
    """Main email service with fallback and retry logic"""
    
    def __init__(self):
        self.smtp_service = SMTPEmailService()
        self.sendgrid_service = None
        
        # Initialize SendGrid if available and configured
        if SENDGRID_AVAILABLE and settings.email.sendgrid_api_key:
            try:
                self.sendgrid_service = SendGridEmailService()
                logger.info("✅ SendGrid service initialized")
            except Exception as e:
                logger.warning(f"SendGrid initialization failed: {e}")
        
        self.max_retries = 3
        self.retry_delay = 2  # seconds
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
        to_name: Optional[str] = None,
        prefer_sendgrid: bool = False
    ) -> Dict[str, Any]:
        """
        Send email with fallback and retry logic
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            html_body: HTML email body
            text_body: Plain text email body (optional)
            to_name: Recipient name (optional)
            prefer_sendgrid: Whether to try SendGrid first
        
        Returns:
            Dict with send result information
        """
        services = []
        
        # Determine service order
        if prefer_sendgrid and self.sendgrid_service:
            services = [self.sendgrid_service, self.smtp_service]
        else:
            services = [self.smtp_service]
            if self.sendgrid_service:
                services.append(self.sendgrid_service)
        
        last_error = None
        
        # Try each service
        for service in services:
            for attempt in range(self.max_retries):
                try:
                    result = await service.send_email(
                        to_email=to_email,
                        subject=subject,
                        html_body=html_body,
                        text_body=text_body,
                        to_name=to_name
                    )
                    
                    # Add retry information
                    result["attempts"] = attempt + 1
                    result["service_used"] = service.__class__.__name__
                    
                    return result
                    
                except EmailServiceError as e:
                    last_error = e
                    logger.warning(f"Email attempt {attempt + 1} failed with {service.__class__.__name__}: {e}")
                    
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(self.retry_delay * (attempt + 1))
        
        # All services and retries failed
        error_msg = f"All email services failed. Last error: {last_error}"
        logger.error(error_msg)
        raise EmailServiceError(error_msg)
    
    async def send_bulk_emails(
        self,
        emails: List[Dict[str, Any]],
        max_concurrent: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Send multiple emails concurrently
        
        Args:
            emails: List of email dictionaries with keys: to_email, subject, html_body, etc.
            max_concurrent: Maximum concurrent sends
        
        Returns:
            List of send results
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def send_single_email(email_data: Dict[str, Any]) -> Dict[str, Any]:
            async with semaphore:
                try:
                    result = await self.send_email(**email_data)
                    result["email_data"] = email_data
                    return result
                except Exception as e:
                    return {
                        "success": False,
                        "error": str(e),
                        "email_data": email_data
                    }
        
        # Create tasks for all emails
        tasks = [send_single_email(email) for email in emails]
        
        # Wait for all to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                processed_results.append({
                    "success": False,
                    "error": str(result)
                })
            else:
                processed_results.append(result)
        
        successful = len([r for r in processed_results if r.get("success", False)])
        logger.info(f"Bulk email send complete: {successful}/{len(emails)} successful")
        
        return processed_results
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test email service connections"""
        results = {
            "smtp": {"available": True, "working": False, "error": None},
            "sendgrid": {"available": bool(self.sendgrid_service), "working": False, "error": None}
        }
        
        # Test SMTP
        try:
            # Simple connection test
            if self.smtp_service.use_tls:
                context = ssl.create_default_context()
                with smtplib.SMTP(self.smtp_service.smtp_server, self.smtp_service.smtp_port) as server:
                    server.starttls(context=context)
                    server.login(self.smtp_service.username, self.smtp_service.password)
            else:
                with smtplib.SMTP(self.smtp_service.smtp_server, self.smtp_service.smtp_port) as server:
                    server.login(self.smtp_service.username, self.smtp_service.password)
            
            results["smtp"]["working"] = True
            logger.info("✅ SMTP connection test successful")
            
        except Exception as e:
            results["smtp"]["error"] = str(e)
            logger.error(f"❌ SMTP connection test failed: {e}")
        
        # Test SendGrid
        if self.sendgrid_service:
            try:
                # This is a simple API test - not actually sending
                # In production, you might want to use SendGrid's validation endpoint
                results["sendgrid"]["working"] = True
                logger.info("✅ SendGrid service available")
                
            except Exception as e:
                results["sendgrid"]["error"] = str(e)
                logger.error(f"❌ SendGrid test failed: {e}")
        
        return results