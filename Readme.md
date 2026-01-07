# 🎓 Face Recognition Attendance System (with Liveness Detection)

A desktop-based **Face Recognition Attendance System** built using **Python**, **OpenCV**, and **MediaPipe**, featuring **blink-based liveness detection** to prevent spoofing using photos or videos. The system provides real-time face recognition, automatic attendance marking, and subject-wise CSV management through a simple GUI.

---

## 🚀 Features

- 👤 Face recognition using `face_recognition` (dlib-based embeddings)
- 👁️ Blink-based liveness detection using Eye Aspect Ratio (EAR)
- 📸 Real-time webcam feed with bounding boxes and status display
- 🗂️ Subject-wise attendance management
- 📅 Automatic date-wise attendance columns
- 🖥️ Desktop GUI built with Tkinter
- 💾 CSV-based persistent storage
- 🔒 Prevents attendance via printed photos or static images

---

## 🛠️ Tech Stack

- **Language:** Python 3
- **Computer Vision:** OpenCV
- **Face Recognition:** face_recognition (dlib)
- **Liveness Detection:** MediaPipe Face Mesh
- **GUI:** Tkinter
- **Data Handling:** Pandas
- **Utilities:** SciPy, Pillow

---

## 📁 Project Structure

Face-Recognition-Attendance/
│
├── known_faces/ # Student images (one face per image)
│ ├── John_Doe.jpg
│ └── Alice.png
│
├── Subjects/ # Subject-wise attendance CSV files
│ ├── Math.csv
│ └── Physics.csv
│
├── attendance_app.py # Main application script
├── README.md
└── requirements.txt


---

## 🧠 System Workflow

1. Load student images from `known_faces/`
2. Encode faces at application startup
3. Select or create a subject
4. Start webcam feed
5. Detect face and match with known encodings
6. Perform blink-based liveness check
7. Mark attendance as **Present (P)**
8. Save attendance to CSV on exit

---

## 👁️ Liveness Detection (Blink-Based)

- Eye landmarks extracted using MediaPipe Face Mesh
- Eye Aspect Ratio (EAR) computed per frame
- A blink is detected when EAR drops below a threshold
- Attendance is marked only after successful blink confirmation

---

## ⚙️ Installation

2️⃣ Install Dependencies
pip install -r requirements.txt
⚠️ face_recognition requires CMake and dlib to be properly installed.

## 📌 Usage Instructions

1. Add student images to the `known_faces/` directory  
   - One clear face per image  
   - Image filename should match the student name  

2. Launch the application

3. Select an existing subject or create a new subject

4. Click **Start Camera**

5. Blink naturally to confirm liveness

6. Click **Save & Exit** to store attendance

---

## 📊 Attendance CSV Format

```csv
Name,2026-01-07
John_Doe,P
Alice,A

P → Present

A → Absent

## 🔐 Security & Limitations

- ✔️ Prevents spoofing using static images  
- ✔️ Requires real human interaction (blink-based liveness detection)  
- ❌ Does not handle advanced spoofing techniques (video replay, deepfakes)  
- ❌ Supports only single-face detection at a time  

---

## 🌱 Future Enhancements

- Multi-face tracking  
- Deep learning–based anti-spoofing  
- Web-based interface (FastAPI + React)  
- Cloud database integration  
- Role-based authentication  
