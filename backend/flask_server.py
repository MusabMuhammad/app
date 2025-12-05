"""
Flask Backend Server for Twitter Automation
This connects your existing script.py with the React frontend

Installation:
pip install flask flask-cors

Usage:
python server.py
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import asyncio
import sys
from pathlib import Path

# Import your existing TwitterAutomation class
# Make sure script.py is in the same folder
from script import TwitterAutomation, CONFIG

app = Flask(__name__)
CORS(app)  # Allow React frontend to connect

# Global bot instance
bot = TwitterAutomation()
bot_initialized = False

@app.route('/api/health', methods=['GET'])
def health_check():
    """Check if server is running"""
    return jsonify({
        'status': 'running',
        'bot_logged_in': bot.is_logged_in
    })

@app.route('/api/scrape', methods=['POST'])
def scrape_leads():
    """Scrape leads endpoint"""
    try:
        data = request.json
        keyword = data.get('keyword')
        num_leads = data.get('num_leads', 50)
        
        if not keyword:
            return jsonify({'error': 'Keyword is required'}), 400
        
        # Run async function
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        filename = loop.run_until_complete(
            bot.scrape_leads(keyword, num_leads, use_concurrent=False)
        )
        
        if filename:
            return jsonify({
                'success': True,
                'filename': filename,
                'leads_count': num_leads,
                'message': f'Successfully scraped leads to {filename}'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Scraping failed'
            }), 500
            
    except Exception as e:
        print(f"Error in scrape_leads: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/send-dms', methods=['POST'])
def send_dms():
    """Send DMs endpoint"""
    try:
        data = request.json
        csv_file = data.get('csv_file')
        message_template = data.get('message_template')
        
        if not csv_file or not message_template:
            return jsonify({'error': 'CSV file and message template are required'}), 400
        
        # Check if file exists
        if not Path(csv_file).exists():
            return jsonify({'error': f'File not found: {csv_file}'}), 404
        
        # Run async function
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        loop.run_until_complete(
            bot.send_dms(csv_file, message_template)
        )
        
        return jsonify({
            'success': True,
            'message': 'DM campaign completed',
            'success_count': 'Check dm_log file for details',
            'total_count': 'Check dm_log file for details'
        })
            
    except Exception as e:
        print(f"Error in send_dms: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/initialize', methods=['POST'])
def initialize_bot():
    """Initialize bot and handle login"""
    global bot_initialized
    
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # This will handle login
        success = loop.run_until_complete(bot.ensure_logged_in())
        
        if success:
            bot_initialized = True
            return jsonify({
                'success': True,
                'message': 'Bot initialized and logged in'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Login failed'
            }), 500
            
    except Exception as e:
        print(f"Error in initialize_bot: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/list-files', methods=['GET'])
def list_csv_files():
    """List available CSV files"""
    try:
        csv_files = [str(f) for f in Path('.').glob('leads_*.csv')]
        return jsonify({
            'files': csv_files
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 60)
    print("🚀 Twitter Automation Backend Server")
    print("=" * 60)
    print("Server starting on http://localhost:5000")
    print("Make sure to run the React frontend on port 3000")
    print("=" * 60)
    
    # Initialize bot on startup
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(bot.ensure_logged_in())
        print("✓ Bot initialized successfully")
    except Exception as e:
        print(f"⚠️  Bot initialization warning: {e}")
        print("Bot will initialize on first request")
    
    app.run(debug=True, host='0.0.0.0', port=5000)