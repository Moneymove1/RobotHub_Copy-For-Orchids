"""
Email Service
SendGrid integration for transactional emails
"""
import logging
from typing import Optional
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content, HtmlContent
from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    """Email service using SendGrid"""
    
    def __init__(self):
        self.api_key = getattr(settings, 'SENDGRID_API_KEY', None)
        self.from_email = getattr(settings, 'SENDGRID_FROM_EMAIL', 'support@robottraderhub.com')
        self.from_name = getattr(settings, 'SENDGRID_FROM_NAME', 'RobotTraderHub')
        self.client = None
        
        if self.api_key:
            try:
                self.client = SendGridAPIClient(self.api_key)
                logger.info("✅ SendGrid client initialized")
            except Exception as e:
                logger.error(f"Failed to initialize SendGrid: {e}")
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None
    ) -> bool:
        """Send email via SendGrid"""
        if not self.client:
            logger.warning("SendGrid client not initialized - email not sent")
            return False
        
        try:
            message = Mail(
                from_email=Email(self.from_email, self.from_name),
                to_emails=To(to_email),
                subject=subject,
                html_content=HtmlContent(html_content)
            )
            
            response = self.client.send(message)
            
            if response.status_code in [200, 201, 202]:
                logger.info(f"✅ Email sent to {to_email}: {subject}")
                return True
            else:
                logger.error(f"SendGrid error: {response.status_code} - {response.body}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    async def send_order_confirmation(
        self, 
        email: str, 
        first_name: str, 
        product_name: str, 
        amount: float,
        temp_password: str
    ) -> bool:
        """Send order confirmation with temporary password"""
        
        login_url = "http://localhost:3002/login"
        if getattr(settings, 'APP_ENV', 'development') == 'production':
            login_url = "https://robottraderhub.com/login"
        
        subject = f"🎉 Bienvenue chez RobotTraderHub - Commande Confirmée"
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
        </head>
        <body style="margin: 0; padding: 0; background-color: #0f172a; font-family: 'SF Pro Display', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
            <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #0f172a; padding: 40px 20px;">
                <tr>
                    <td align="center">
                        <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="background: linear-gradient(145deg, rgba(30, 41, 59, 0.9), rgba(15, 23, 42, 0.95)); border-radius: 24px; border: 1px solid rgba(255,255,255,0.1); overflow: hidden;">
                            
                            <!-- Header -->
                            <tr>
                                <td style="padding: 40px 40px 20px; text-align: center;">
                                    <div style="font-size: 32px; font-weight: 700; color: #10b981;">
                                        RobotTraderHub
                                    </div>
                                </td>
                            </tr>
                            
                            <!-- Success Icon -->
                            <tr>
                                <td style="padding: 20px; text-align: center;">
                                    <div style="width: 80px; height: 80px; margin: 0 auto; background: linear-gradient(135deg, #10b981, #059669); border-radius: 50%; line-height: 80px; box-shadow: 0 0 40px rgba(16, 185, 129, 0.4);">
                                        <span style="font-size: 40px; color: white;">✓</span>
                                    </div>
                                </td>
                            </tr>
                            
                            <!-- Main Content -->
                            <tr>
                                <td style="padding: 20px 40px;">
                                    <h1 style="color: #ffffff; font-size: 28px; margin: 0 0 10px; text-align: center;">
                                        Merci {first_name}! 🎉
                                    </h1>
                                    <p style="color: #94a3b8; font-size: 16px; text-align: center; margin: 0 0 30px;">
                                        Votre commande a été traitée avec succès.
                                    </p>
                                </td>
                            </tr>
                            
                            <!-- Order Details -->
                            <tr>
                                <td style="padding: 0 40px 20px;">
                                    <div style="background: rgba(30, 41, 59, 0.8); border-radius: 16px; padding: 24px; border: 1px solid rgba(255,255,255,0.1);">
                                        <table width="100%" cellspacing="0" cellpadding="0">
                                            <tr>
                                                <td style="color: #94a3b8; padding: 8px 0;">Produit:</td>
                                                <td style="color: #ffffff; text-align: right; padding: 8px 0; font-weight: 600;">{product_name}</td>
                                            </tr>
                                            <tr>
                                                <td style="color: #94a3b8; padding: 8px 0;">Montant:</td>
                                                <td style="color: #10b981; text-align: right; padding: 8px 0; font-weight: 700; font-size: 20px;">${amount:.2f}</td>
                                            </tr>
                                        </table>
                                    </div>
                                </td>
                            </tr>
                            
                            <!-- Credentials Box -->
                            <tr>
                                <td style="padding: 0 40px 20px;">
                                    <div style="background: linear-gradient(135deg, rgba(16, 185, 129, 0.15), rgba(6, 182, 212, 0.15)); border-radius: 16px; padding: 24px; border: 1px solid rgba(16, 185, 129, 0.3);">
                                        <h3 style="color: #10b981; margin: 0 0 16px; font-size: 16px; text-transform: uppercase; letter-spacing: 1px;">
                                            📧 Vos Identifiants de Connexion
                                        </h3>
                                        <table width="100%" cellspacing="0" cellpadding="0">
                                            <tr>
                                                <td style="color: #94a3b8; padding: 8px 0;">Email:</td>
                                                <td style="color: #ffffff; text-align: right; padding: 8px 0; font-family: monospace; font-size: 14px;">{email}</td>
                                            </tr>
                                            <tr>
                                                <td style="color: #94a3b8; padding: 8px 0;">Mot de passe temporaire:</td>
                                                <td style="color: #f59e0b; text-align: right; padding: 8px 0; font-family: monospace; font-size: 16px; font-weight: 700;">{temp_password}</td>
                                            </tr>
                                        </table>
                                        <p style="color: #94a3b8; font-size: 12px; margin: 16px 0 0; text-align: center;">
                                            ⚠️ Changez votre mot de passe après la première connexion
                                        </p>
                                    </div>
                                </td>
                            </tr>
                            
                            <!-- CTA Button -->
                            <tr>
                                <td style="padding: 20px 40px 40px;">
                                    <a href="{login_url}" style="display: block; background: linear-gradient(135deg, #10b981, #059669); color: #ffffff; text-decoration: none; padding: 18px 24px; border-radius: 12px; font-size: 18px; font-weight: 600; text-align: center; box-shadow: 0 10px 30px rgba(16, 185, 129, 0.3);">
                                        Se Connecter Maintenant →
                                    </a>
                                </td>
                            </tr>
                            
                            <!-- Footer -->
                            <tr>
                                <td style="padding: 30px; text-align: center; border-top: 1px solid rgba(255,255,255,0.1);">
                                    <p style="color: #64748b; font-size: 12px; margin: 0;">
                                        © 2024 RobotTraderHub. Tous droits réservés.
                                    </p>
                                    <p style="color: #475569; font-size: 11px; margin: 8px 0 0;">
                                        Questions? support@robottraderhub.com
                                    </p>
                                </td>
                            </tr>
                            
                        </table>
                    </td>
                </tr>
            </table>
        </body>
        </html>
        """
        
        return await self.send_email(email, subject, html_content)
    
    async def send_onboarding_welcome(
        self, 
        email: str, 
        first_name: str, 
        product_name: str, 
        onboarding_url: str,
        temp_password: str
    ) -> bool:
        """Send welcome email with onboarding link"""
        
        subject = f"🚀 Bienvenue chez RobotTraderHub - Votre accès trading"
        
        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; background: #0f172a; color: #e2e8f0; padding: 40px;">
            <h1 style="color: #10b981;">Bienvenue, {first_name}!</h1>
            <p>Votre commande pour <strong>{product_name}</strong> est confirmée.</p>
            <p>Nous avons préparé un guide d'installation étape par étape pour vous aider à démarrer rapidement.</p>
            
            <div style="background: rgba(16, 185, 129, 0.1); border: 1px solid #10b981; border-radius: 12px; padding: 24px; text-align: center; margin: 30px 0;">
                <p>Cliquez sur le lien ci-dessous pour commencer votre configuration:</p>
                <a href="{onboarding_url}" style="background-color: #10b981; color: white; padding: 16px 32px; text-decoration: none; border-radius: 8px; display: inline-block; font-weight: bold; font-size: 18px;">
                    Démarrer l'Installation →
                </a>
            </div>
            
            <p style="font-size: 14px; color: #94a3b8;">
                Vos identifiants temporaires (pour connexion manuelle):<br>
                Email: {email}<br>
                Mot de passe: <code>{temp_password}</code>
            </p>
            
            <p>Bon Trading!<br>L'équipe RobotTraderHub</p>
        </body>
        </html>
        """
        
        return await self.send_email(email, subject, html_content)
    
    async def send_welcome_email(self, email: str, first_name: str):
        """Send welcome email to new user"""
        subject = f"Bienvenue chez RobotTraderHub, {first_name}!"
        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; background: #0f172a; color: #e2e8f0; padding: 40px;">
            <h1 style="color: #10b981;">Bienvenue chez RobotTraderHub!</h1>
            <p>Bonjour {first_name},</p>
            <p>Merci d'avoir rejoint RobotTraderHub. Nous sommes ravis de vous avoir parmi nous!</p>
            <p>Pour commencer:</p>
            <ul>
                <li>Connectez votre compte MT5</li>
                <li>Explorez nos signaux de trading</li>
                <li>Configurez votre robot de trading automatisé</li>
            </ul>
            <p>Si vous avez des questions, notre équipe support est là pour vous aider.</p>
            <p>Bon Trading!</p>
            <p>L'équipe RobotTraderHub</p>
        </body>
        </html>
        """
        return await self.send_email(email, subject, html_content)
    
    async def send_password_reset_email(self, email: str, reset_token: str):
        """Send password reset email"""
        reset_url = f"http://localhost:3002/reset-password?token={reset_token}"
        subject = "Réinitialisation de mot de passe - RobotTraderHub"
        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; background: #0f172a; color: #e2e8f0; padding: 40px;">
            <h1 style="color: #10b981;">Réinitialiser Votre Mot de Passe</h1>
            <p>Vous avez demandé une réinitialisation de mot de passe. Cliquez sur le bouton ci-dessous:</p>
            <p style="text-align: center;">
                <a href="{reset_url}" style="background-color: #10b981; color: white; padding: 12px 24px; text-decoration: none; border-radius: 8px; display: inline-block;">Réinitialiser</a>
            </p>
            <p>Ce lien expire dans 1 heure.</p>
            <p>Si vous n'avez pas fait cette demande, ignorez cet email.</p>
            <p>L'équipe RobotTraderHub</p>
        </body>
        </html>
        """
        return await self.send_email(email, subject, html_content)
    
    async def send_payment_confirmation(self, email: str, first_name: str, product_name: str, amount: float):
        """Send payment confirmation email (legacy - use send_order_confirmation)"""
        return await self.send_order_confirmation(email, first_name, product_name, amount, "N/A")
    
    async def send_otp_email(self, email: str, code: str, purpose: str = "verification") -> bool:
        """Send 6-digit OTP verification email"""
        
        purpose_text = {
            "verification": ("Vérification de votre email", "pour vérifier votre adresse email"),
            "password_reset": ("Réinitialisation du mot de passe", "pour réinitialiser votre mot de passe"),
            "login": ("Code de connexion", "pour vous connecter")
        }
        
        title, reason = purpose_text.get(purpose, ("Code de vérification", "pour continuer"))
        
        subject = f"🔐 {title}: {code}"
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
        </head>
        <body style="margin: 0; padding: 0; background-color: #0f172a; font-family: 'SF Pro Display', -apple-system, BlinkMacSystemFont, sans-serif;">
            <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #0f172a; padding: 40px 20px;">
                <tr>
                    <td align="center">
                        <table role="presentation" width="500" cellspacing="0" cellpadding="0" style="background: linear-gradient(145deg, #1e293b, #0f172a); border-radius: 24px; border: 1px solid rgba(16, 185, 129, 0.3);">
                            
                            <!-- Header -->
                            <tr>
                                <td style="padding: 40px 40px 20px; text-align: center;">
                                    <div style="font-size: 28px; font-weight: 700; color: #10b981;">
                                        🤖 RobotTraderHub
                                    </div>
                                </td>
                            </tr>
                            
                            <!-- Title -->
                            <tr>
                                <td style="padding: 0 40px; text-align: center;">
                                    <h1 style="color: #ffffff; font-size: 22px; margin: 0;">{title}</h1>
                                    <p style="color: #94a3b8; font-size: 14px; margin-top: 8px;">
                                        Utilisez ce code {reason}
                                    </p>
                                </td>
                            </tr>
                            
                            <!-- Code Box -->
                            <tr>
                                <td style="padding: 30px 40px; text-align: center;">
                                    <div style="background: rgba(16, 185, 129, 0.15); border: 2px solid #10b981; border-radius: 16px; padding: 25px; display: inline-block;">
                                        <div style="font-size: 42px; font-weight: 700; color: #10b981; letter-spacing: 12px; font-family: monospace;">
                                            {code}
                                        </div>
                                    </div>
                                    <p style="color: #64748b; font-size: 12px; margin-top: 15px;">
                                        ⏱️ Ce code expire dans 10 minutes
                                    </p>
                                </td>
                            </tr>
                            
                            <!-- Security Notice -->
                            <tr>
                                <td style="padding: 0 40px 40px;">
                                    <div style="background: rgba(245, 158, 11, 0.1); border-left: 4px solid #f59e0b; padding: 12px 16px; border-radius: 8px;">
                                        <p style="color: #fbbf24; font-size: 13px; margin: 0;">
                                            ⚠️ Ne partagez jamais ce code. RobotTraderHub ne vous le demandera jamais par téléphone.
                                        </p>
                                    </div>
                                </td>
                            </tr>
                            
                            <!-- Footer -->
                            <tr>
                                <td style="padding: 20px 40px 30px; text-align: center; border-top: 1px solid rgba(255,255,255,0.1);">
                                    <p style="color: #64748b; font-size: 11px; margin: 0;">
                                        Si vous n'avez pas demandé ce code, ignorez cet email.
                                    </p>
                                </td>
                            </tr>
                            
                        </table>
                    </td>
                </tr>
            </table>
        </body>
        </html>
        """
        
        # Log for development
        logger.info(f"📧 OTP Email to {email}: Code = {code} (Purpose: {purpose})")
        
        return await self.send_email(email, subject, html_content)


email_service = EmailService()
