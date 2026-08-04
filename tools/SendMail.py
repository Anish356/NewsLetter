import win32com.client as win32


def send_newsletter_email(
    html: str,
    to: str,
    subject: str = "TSS AI Monthly Newsletter",
    cc: str = "",
    bcc: str = "",
):
    """
    Send an HTML newsletter via Outlook.

    Args:
        html: Newsletter HTML
        to: Recipient email(s), separated by ';'
        subject: Email subject
        cc: CC recipients
        bcc: BCC recipients
    """

    outlook = win32.Dispatch("Outlook.Application")
    mail = outlook.CreateItem(0)

    mail.To = to
    mail.CC = cc
    mail.BCC = bcc
    mail.Subject = subject
    mail.HTMLBody = html

    mail.Send()

    print("✅ Newsletter sent successfully.")