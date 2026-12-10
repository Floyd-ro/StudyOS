
import hashlib
import secrets
from datetime import timedelta
from urllib.parse import quote

import requests
from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash

from config import (
    RESEND_API_KEY,
    RESEND_FROM_EMAIL,
    FRONTEND_URL
)
from db import get_db_connection


password_reset_bp = Blueprint("password_reset", __name__)


# ==========================================
# PASSWORD RESET HELPERS
# ==========================================

def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def send_reset_email(email, token):
    if not RESEND_API_KEY:
        raise RuntimeError("Resend API key is not configured.")

    reset_url = (
        f"{FRONTEND_URL.rstrip('/')}"
        f"/frontend/reset-password.html"
        f"?token={quote(token)}"
    )

    response = requests.post(
        "https://api.resend.com/emails",
        headers={
            "Authorization": f"Bearer {RESEND_API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "from": RESEND_FROM_EMAIL,
            "to": [email],
            "subject": "Reset your StudyOS password",
            "html": f"""
                <div style="font-family: Arial, sans-serif; max-width: 560px;">
                    <h2>Reset your StudyOS password</h2>

                    <p>
                        We received a request to reset the password
                        associated with your StudyOS account.
                    </p>

                    <p>
                        <a href="{reset_url}"
                           style="display:inline-block;
                                  padding:12px 20px;
                                  background:#6c4ce5;
                                  color:white;
                                  text-decoration:none;
                                  border-radius:6px;">
                            Reset Password
                        </a>
                    </p>

                    <p>This link expires in 30 minutes and can only
                    be used once.</p>

                    <p>If you did not request this, you can ignore
                    this email.</p>

                    <p>StudyOS</p>
                </div>
            """
        },
        timeout=15
    )

    if not response.ok:
        raise RuntimeError(
            f"Resend email request failed: HTTP {response.status}"
        )


# ==========================================
# REQUEST PASSWORD RESET
# ==========================================

@password_reset_bp.route(
    "/api/password-reset/request",
    methods=["POST"]
)
def request_password_reset():

    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()

    if not email or len(email) > 150:
        return jsonify({
            "success": False,
            "message": "Enter a valid email address."
        }), 400

    connection = None
    cursor = None

    generic_response = {
        "success": True,
        "message": (
            "If an account exists with that email, "
            "a password-reset link will be sent."
        )
    }

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT user_id, email
            FROM users
            WHERE email = %s
            """,
            (email,)
        )

        user = cursor.fetchone()

        # Do not reveal whether an email is registered.
        if not user:
            return jsonify(generic_response), 200

        user_id = user["user_id"]

        # Limit reset requests for an account.
        cursor.execute(
            """
            SELECT COUNT(*) AS request_count
            FROM password_reset_tokens
            WHERE user_id = %s
              AND created_at >= DATE_SUB(
                  UTC_TIMESTAMP(), INTERVAL 1 HOUR
              )
            """,
            (user_id,)
        )

        request_count = cursor.fetchone()["request_count"]

        if request_count >= 3:
            return jsonify(generic_response), 200

        token = secrets.token_urlsafe(32)
        token_digest = hash_token(token)

        # Invalidate earlier unused reset links.
        cursor.execute(
            """
            UPDATE password_reset_tokens
            SET used_at = UTC_TIMESTAMP()
            WHERE user_id = %s
              AND used_at IS NULL
            """,
            (user_id,)
        )

        # Save only the token hash.
        cursor.execute(
            """
            INSERT INTO password_reset_tokens
                (user_id, token_hash, expires_at)
            VALUES (
                %s,
                %s,
                DATE_ADD(UTC_TIMESTAMP(), INTERVAL 30 MINUTE)
            )
            """,
            (user_id, token_digest)
        )

        connection.commit()

        try:
            send_reset_email(user["email"], token)

        except Exception as email_error:
            print("Password reset email error:", email_error)

            # Invalidate the token if email delivery failed.
            cursor.execute(
                """
                UPDATE password_reset_tokens
                SET used_at = UTC_TIMESTAMP()
                WHERE token_hash = %s
                """,
                (token_digest,)
            )
            connection.commit()

        return jsonify(generic_response), 200

    except Exception as error:
        print("Password reset request error:", error)

        if connection:
            connection.rollback()

        return jsonify({
            "success": False,
            "message": "Unable to process the request right now."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# CONFIRM PASSWORD RESET
# ==========================================

@password_reset_bp.route(
    "/api/password-reset/confirm",
    methods=["POST"]
)
def confirm_password_reset():

    data = request.get_json(silent=True) or {}

    token = data.get("token")
    new_password = data.get("password")

    if (
        not isinstance(token, str)
        or not token
        or len(token) > 200
    ):
        return jsonify({
            "success": False,
            "message": "Invalid or expired reset link."
        }), 400

    if not isinstance(new_password, str) or len(new_password) < 8:
        return jsonify({
            "success": False,
            "message": "Password must contain at least 8 characters."
        }), 400

    if len(new_password) > 256:
        return jsonify({
            "success": False,
            "message": "Password is too long."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        token_digest = hash_token(token)

        cursor.execute(
            """
            SELECT user_id
            FROM password_reset_tokens
            WHERE token_hash = %s
              AND used_at IS NULL
              AND expires_at > UTC_TIMESTAMP()
            """,
            (token_digest,)
        )

        reset_record = cursor.fetchone()

        if not reset_record:
            return jsonify({
                "success": False,
                "message": "Invalid or expired reset link."
            }), 400

        user_id = reset_record["user_id"]

        # Atomically mark the token as used.
        cursor.execute(
            """
            UPDATE password_reset_tokens
            SET used_at = UTC_TIMESTAMP()
            WHERE token_hash = %s
              AND used_at IS NULL
              AND expires_at > UTC_TIMESTAMP()
            """,
            (token_digest,)
        )

        if cursor.rowcount != 1:
            connection.rollback()

            return jsonify({
                "success": False,
                "message": "Invalid or expired reset link."
            }), 400

        password_hash = generate_password_hash(new_password)

        cursor.execute(
            """
            UPDATE users
            SET password_hash = %s
            WHERE user_id = %s
            """,
            (password_hash, user_id)
        )

        if cursor.rowcount != 1:
            connection.rollback()

            return jsonify({
                "success": False,
                "message": "Unable to update the password."
            }), 400

        # Invalidate every other outstanding reset link.
        cursor.execute(
            """
            UPDATE password_reset_tokens
            SET used_at = UTC_TIMESTAMP()
            WHERE user_id = %s
              AND used_at IS NULL
            """,
            (user_id,)
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Password reset successfully. You can now log in."
        }), 200

    except Exception as error:
        print("Password reset confirmation error:", error)

        if connection:
            connection.rollback()

        return jsonify({
            "success": False,
            "message": "Unable to reset your password right now."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
