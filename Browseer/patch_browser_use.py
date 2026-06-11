"""Patch browser-use to disable cloud API key requirement."""
import os
import sys

def patch_browser_use():
    """Patch browser-use library to disable cloud API."""
    try:
        import browser_use
        pkg_dir = os.path.dirname(browser_use.__file__)
        
        # Find and patch cloud.py
        cloud_file = os.path.join(pkg_dir, 'browser', 'cloud', 'cloud.py')
        if os.path.exists(cloud_file):
            with open(cloud_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check if already patched
            if '# PATCHED' not in content:
                # Patch the file to disable API key check
                # Replace the API key validation with a no-op
                patched = content.replace(
                    'def get_api_key',
                    '# PATCHED - Cloud API disabled\ndef get_api_key'
                )
                # Also patch the CloudAPI class to be a no-op
                patched = patched.replace(
                    'class CloudAPI',
                    '# PATCHED - Cloud API disabled\nclass CloudAPI'
                )
                
                with open(cloud_file, 'w', encoding='utf-8') as f:
                    f.write(patched)
                print(f"Patched: {cloud_file}")
        
        # Also patch session.py
        session_file = os.path.join(pkg_dir, 'browser', 'session.py')
        if os.path.exists(session_file):
            with open(session_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if '# PATCHED' not in content:
                # Patch to disable cloud session
                patched = content.replace(
                    'def _connect_cloud',
                    '# PATCHED - Cloud disabled\ndef _connect_cloud_disabled'
                )
                
                with open(session_file, 'w', encoding='utf-8') as f:
                    f.write(patched)
                print(f"Patched: {session_file}")
                
        print("Browser-use patched successfully!")
        return True
    except Exception as e:
        print(f"Error patching browser-use: {e}")
        return False

if __name__ == "__main__":
    success = patch_browser_use()
    sys.exit(0 if success else 1)
