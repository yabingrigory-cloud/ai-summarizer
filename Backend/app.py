from flask import Flask, request, jsonify
from flask_cors import CORS
from google import genai
from youtube_transcript_api import YouTubeTranscriptApi
import fitz  # PyMuPDF
from dotenv import load_dotenv
import os
import re


load_dotenv()


client = genai.Client()

app = Flask(__name__)


CORS(app, origins="http://localhost:3000")

def get_summary(prompt):
    """
    Helper function to send prompts to the modern Gemini 2.5 Flash model layer.
    """
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    return response.text


@app.route('/summarize/text', methods=['POST'])    
def summarize_text():
    try:
        data = request.get_json()
        if not data or 'text' not in data:
            return jsonify({"error": "Missing 'text' parameter in request body"}), 400
            
        text = data['text']
        prompt = f"Summarize the following text:\n{text}"
        summary = get_summary(prompt)
        return jsonify({"summary": summary})
    except Exception as e:
        print(f"Text Summarization Error: {str(e)}")
        return jsonify({"error": "An internal error occurred during text processing"}), 500


@app.route('/summarize/pdf', methods=['POST']) 
def summarize_pdf():   
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file part found in request"}), 400
            
        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected for uploading"}), 400

        doc = fitz.open(stream=file.read(), filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
            
        if not text.strip():
            return jsonify({"error": "The uploaded PDF appears to be empty or consists solely of images"}), 400

        prompt = f"Summarize the following pdf content:\n{text}"
        summary = get_summary(prompt) 
        return jsonify({"summary": summary})  
    except Exception as e:
        print(f"PDF Summarization Error: {str(e)}")
        return jsonify({"error": "An internal error occurred while parsing the PDF"}), 500


@app.route('/summarize/youtube', methods=['POST']) 
def summarize_youtube():      
    try:
        data = request.get_json()
        if not data or 'url' not in data:
            return jsonify({"error": "Missing 'url' parameter in request body"}), 400
            
        url = data['url']
        
      
        regex = r'(?:youtube\.com\/(?:[^\/]+\/.+\/|(?:v|e(?:mbed)?)\/|shorts\/|user\/[^\/]+\/|embed\/|watch\?(?:.*&)?v=)|youtu\.be\/)([a-zA-Z0-9_-]{11})'
        match = re.search(regex, url)
        
        if not match:
            return jsonify({'error': 'Invalid YouTube URL format supplied'}), 400
            
        video_id = match.group(1)

       
        api = YouTubeTranscriptApi()
        transcript = api.fetch(video_id)

       
        text = " ".join([t.text for t in transcript])
        
        prompt = f"Summarize this youtube video transcript:\n{text}"
        summary = get_summary(prompt)
        return jsonify({'summary': summary})
        
    except Exception as e:
        print(f"Error extracting transcript: {str(e)}")
        return jsonify({
            'error': 'Could not retrieve transcript. Ensure the video exists and has English captions enabled.'
        }), 500


if __name__ == '__main__':
    
    app.run(debug=True, port=5000)