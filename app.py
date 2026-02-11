from flask import Flask, request, jsonify
import confidence9  # Your existing video analysis module
import audio2  # Your existing audio analysis module
from flask_cors import CORS
import resume
import json
import os
import math
from flask import Flask, request, jsonify
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from pymongo import MongoClient
app = Flask(__name__)
CORS(app)  # Enable Cross-Origin Resource Sharing for React frontend
bcrypt = Bcrypt(app)


# Replace with your MongoDB Atlas connection string
MONGO_URI = "mongodb+srv://saigreeshmakota59:Greeshma11@cluster0.8f5aj.mongodb.net/"
client = MongoClient(MONGO_URI)
db = client["mydatabase"]
users_collection = db["users"]

@app.route("/register", methods=["POST"])
def register():
    data = request.json
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if users_collection.find_one({"email": email}):
        return jsonify({"error": "User already exists"}), 400

    hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")
    user_data = {"name": name, "email": email, "password": hashed_password}

    users_collection.insert_one(user_data)
    return jsonify({"message": "User registered successfully"}), 201

# Login Route
@app.route("/login", methods=["POST"])
def login():
    data = request.json
    email = data.get("email")
    password = data.get("password")

    user = users_collection.find_one({"email": email})
    if user and bcrypt.check_password_hash(user["password"], password):
        return jsonify({"message": "Login successful", "user": {"name": user["name"], "email": user["email"]}}), 200
    else:
        return jsonify({"error": "Invalid credentials"}), 401

@app.route('/resume', methods=['POST'])
def process_resume():
    file = request.files.get('resume')  # Get the uploaded resume file
    if file:
        # Save the uploaded file
        file_path = f'./uploads/{file.filename}'
        file.save(file_path)#D:\ML-PROJECTS\airesume>curl -X POST -F "resume=@D:\Resume\tcs nqt\Chandra Mouli Resume.pdf" http://127.0.0.1:5000/resume
#D:\ML-PROJECTS\airesume\backend\uploads\WIN_20250117_19_27_50_Pro.mp4
        try:
            # Perform resume analysis
            role = resume.resume_read(file_path)
            
            return jsonify({
                'resume_category': role
            }), 200  # HTTP 200: Success

        except Exception as e:
            return jsonify({'error': str(e)}), 500  # HTTP 500: Internal Server Error

    return jsonify({'error': 'No file provided'}), 400  # HTTP 400: Bad Request



@app.route('/results/dashboard_data', methods=['GET'])
def get_dashboard_data():
    file_path = './results/dashboard_data.json'

    try:
        with open(file_path, 'r') as file:
            data = json.load(file)
            processed_data = []
            total_overall_confidence = 0
            valid_overall_count = 0

            for entry in data:
                # Filter valid questions (only digits and <= 5)
                if entry["question_number"].isdigit() and int(entry["question_number"]) <= 5:
                    # Add the entry to the processed list
                    processed_data.append(entry)
                    
                    # Calculate total for valid overall confidence values
                    overall_conf = entry.get("overall_confidence")
                    if not (math.isnan(overall_conf) if isinstance(overall_conf, float) else False):
                        total_overall_confidence += overall_conf
                        valid_overall_count += 1

            # Calculate the interview confidence
            interview_confidence = total_overall_confidence / valid_overall_count if valid_overall_count > 0 else 0

            # Add the interview confidence as a new entry
            processed_data.append({"interview_confidence": interview_confidence})

            # Return the processed data
            response = jsonify(processed_data)
            response.status_code = 200

        # Delete the file after generating the response
        os.remove(file_path)

        return response

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/analyze', methods=['POST'])
def analyze():
    file = request.files.get('video')  # Get the uploaded video file
    if file:
        # Save the uploaded file to a temporary directory
        file_path = f'./uploads/{file.filename}'
        file.save(file_path)

        try:
            # Perform video analysis
            video_result = confidence9.process_video(file_path) *100

            # Perform audio analysis
            audio_result = audio2.main(file_path)
            print(audio_result)
            
            overall_confidence = (0.6 * video_result + 0.4 * audio_result)

            # Extract question number from the filename
            filename = file.filename
            question_number = filename.split('_')[1] if len(filename.split('_')) > 1 else "unknown"

            # Load existing data from dashboard_data.json or initialize an empty list
            json_file_path = 'E:/Resume AI/backend/results/dashboard_data.json'
            try:
                with open(json_file_path, 'r') as json_file:
                    dashboard_data = json.load(json_file)
            except (FileNotFoundError, json.JSONDecodeError):
                dashboard_data = []

            # Add the new data entryE:\Resume AI\backend\results
            dashboard_data.append({
                'question_number': question_number,
                'video_confidence': video_result,
                'audio_confidence': audio_result,
                'overall_confidence': overall_confidence
            })

            # Calculate total interview confidence
            # Filter questions with question_number in range 1 to 5
            filtered_data = [
                item for item in dashboard_data
                if item['question_number'] in ['1', '2', '3', '4', '5']
            ]

            # if len(filtered_data) == 5:  # Ensure there are 5 valid questions' data
            #     total_confidence = sum(item['overall_confidence'] for item in filtered_data) / 5
            #     dashboard_data.append({'interview_confidence': total_confidence})

            # Save the updated data back to the JSON file
            with open(json_file_path, 'w') as json_file:
                json.dump(dashboard_data, json_file, indent=4)

            return jsonify({
                'video_confidence': video_result,
                'audio_confidence': audio_result
                # 'overall_confidence': overall_confidence
            }), 200  # HTTP 200: Success


        except Exception as e:
            return jsonify({'error': str(e)}), 500

    return jsonify({'error': 'No file provided'}), 400


if __name__ == '__main__':
    app.run(debug=True)
