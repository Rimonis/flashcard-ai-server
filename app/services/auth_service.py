# app/services/auth_service.py
"""
Firebase authentication service for verifying Firebase ID tokens.
"""

import json
import firebase_admin
from firebase_admin import auth, credentials
from app.config import settings
from typing import Optional, Dict


class AuthService:
    """Service for Firebase authentication token verification."""

    def __init__(self):
        """Initialize Firebase Admin SDK."""
        self._initialized = False
        self._initialize_firebase()

    def _initialize_firebase(self) -> None:
        """Initialize Firebase Admin SDK with credentials."""
        try:
            # Check if Firebase is already initialized
            if not self._initialized:
                if settings.FIREBASE_CREDENTIALS_JSON:
                    cred = credentials.Certificate(json.loads(settings.FIREBASE_CREDENTIALS_JSON))
                else:
                    cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
                firebase_admin.initialize_app(cred, {
                    'projectId': settings.FIREBASE_PROJECT_ID,
                })
                self._initialized = True
                print("[OK] Firebase Admin SDK initialized successfully")
        except Exception as e:
            print(f"[ERROR] Failed to initialize Firebase Admin SDK: {e}")
            raise

    async def verify_token(self, id_token: str) -> Dict[str, any]:
        """
        Verify Firebase ID token and return decoded token with user info.

        Args:
            id_token: Firebase ID token from Authorization header

        Returns:
            Dict containing:
                - uid: User ID
                - email: User email
                - email_verified: Whether email is verified
                - ... other token claims

        Raises:
            ValueError: If token is invalid, expired, or verification fails
        """
        try:
            # Verify the ID token with Firebase
            # This checks:
            # - Token signature is valid
            # - Token is not expired
            # - Token was issued for this project
            decoded_token = auth.verify_id_token(id_token)

            return decoded_token

        except auth.InvalidIdTokenError:
            raise ValueError("Invalid authentication token")
        except auth.ExpiredIdTokenError:
            raise ValueError("Authentication token has expired. Please sign in again.")
        except auth.RevokedIdTokenError:
            raise ValueError("Authentication token has been revoked")
        except auth.CertificateFetchError:
            raise ValueError("Failed to verify token. Please try again.")
        except Exception as e:
            raise ValueError(f"Authentication failed: {str(e)}")

    def get_user_id(self, decoded_token: Dict[str, any]) -> str:
        """
        Extract user ID from decoded token.

        Args:
            decoded_token: Decoded Firebase ID token

        Returns:
            User ID (uid)

        Raises:
            ValueError: If uid is missing from token
        """
        uid = decoded_token.get('uid')
        if not uid:
            raise ValueError("User ID not found in token")
        return uid

    async def check_premium_status(self, user_id: str) -> bool:
        """
        Check if user has Premium subscription.

        This should query Firestore for user's subscription status.
        For now, returns True for all authenticated users.

        TODO: Implement actual Premium status check from Firestore
        Query: /users/{user_id} -> check 'subscription_tier' field

        Args:
            user_id: Firebase user ID

        Returns:
            True if user has Premium subscription, False otherwise
        """
        # TODO: Implement Firestore query
        # Example:
        # from firebase_admin import firestore
        # db = firestore.client()
        # user_doc = db.collection('users').document(user_id).get()
        # if user_doc.exists:
        #     user_data = user_doc.to_dict()
        #     return user_data.get('subscription_tier') == 'premium'
        # return False

        # For now, assume all authenticated users are Premium
        # (Until subscription system is fully implemented)
        return True


# Global auth service instance
auth_service = AuthService()
