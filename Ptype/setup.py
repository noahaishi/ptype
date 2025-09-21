#!/usr/bin/env python3
"""
Setup script for Crypto Trading Assistant
"""

import os
import sys
import subprocess

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version}")
    return True

def install_requirements():
    """Install required packages"""
    print("📦 Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Requirements installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install requirements: {e}")
        return False 

def create_env_file():
    """Create .env file from template"""
    if os.path.exists('.env'):
        print("✅ .env file already exists")
        return True
    
    if os.path.exists('env_example.txt'):
        try:
            with open('env_example.txt', 'r') as src:
                content = src.read()
            with open('.env', 'w') as dst:
                dst.write(content)
            print("✅ Created .env file from template")
            print("⚠️  Please edit .env file with your actual API keys")
            return True
        except Exception as e:
            print(f"❌ Failed to create .env file: {e}")
            return False
    else:
        print("❌ env_example.txt not found")
        return False

def check_api_keys():
    """Check if API keys are configured"""
    from dotenv import load_dotenv
    load_dotenv()
    
    required_keys = [
        'OPENAI_API_KEY',
        'REDDIT_CLIENT_ID',
        'REDDIT_CLIENT_SECRET',
        'TWITTER_BEARER_TOKEN'
        'GEMINI_API_KEY'
        'MORALIS_API_KEY'
    ]
    
    missing_keys = []
    for key in required_keys:
        if not os.getenv(key) or os.getenv(key) == f'your_{key.lower()}_here':
            missing_keys.append(key)
    
    if missing_keys:
        print("⚠️  Missing or placeholder API keys:")
        for key in missing_keys:
            print(f"   - {key}")
        print("Please update your .env file with actual API keys")
        return False
    
    print("✅ All API keys are configured")
    return True

def create_directories():
    """Create necessary directories"""
    directories = ['logs', 'data', 'exports']
    
    for directory in directories:
        if not os.path.exists(directory):
            try:
                os.makedirs(directory)
                print(f"✅ Created directory: {directory}")
            except Exception as e:
                print(f"❌ Failed to create directory {directory}: {e}")
                return False
        else:
            print(f"✅ Directory exists: {directory}")
    
    return True

def main():
    """Main setup function"""
    print("🚀 Setting up Crypto Trading Assistant")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        return False
    
    # Install requirements
    if not install_requirements():
        return False
    
    # Create directories
    if not create_directories():
        return False
    
    # Create .env file
    if not create_env_file():
        return False
    
    # Check API keys
    api_keys_configured = check_api_keys()
    
    print("\n" + "=" * 50)
    if api_keys_configured:
        print("🎉 Setup completed successfully!")
        print("You can now run: python crypto_assistant.py")
    else:
        print("⚠️  Setup completed with warnings")
        print("Please configure your API keys in the .env file before running")
    
    print("\n📚 Next steps:")
    print("1. Get API keys from:")
    print("   - OpenAI: https://platform.openai.com/api-keys")
    print("   - Reddit: https://www.reddit.com/prefs/apps")
    print("   - Twitter: https://developer.twitter.com/en/portal/dashboard")
    print("2. Update .env file with your API keys")
    print("3. Run: python crypto_assistant.py")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
