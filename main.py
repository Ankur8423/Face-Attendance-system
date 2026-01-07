import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import cv2
import face_recognition
from datetime import datetime
import pandas as pd
from scipy.spatial import distance as dist
import mediapipe as mp
import threading
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
from PIL import Image, ImageTk

SUBJECTS_DIR = 'Subjects'
KNOWN_FACES_DIR = 'known_faces'
os.makedirs(SUBJECTS_DIR, exist_ok=True)
os.makedirs(KNOWN_FACES_DIR, exist_ok=True)

class AttendanceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Face Recognition Attendance System")

        self.is_camera_running = False
        self.roster_df = None
        self.subject_name = None
        self.date_col_name = datetime.now().strftime("%Y-%m-%d")
        self.known_encodings = []
        self.known_names = []
        self.liveness_confirmed_for = {}
        self.video_thread = None


        self.EAR_THRESHOLD = 0.20
        self.CONSECUTIVE_FRAMES = 2
        self.BLINK_FRAME_COUNT = 0


        self.create_widgets()

        self.standardize_image_formats()
        self.load_known_faces()

        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(max_num_faces=1, min_detection_confidence=0.5, min_tracking_confidence=0.5)


        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
  
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(side=tk.TOP, fill=tk.X)

        self.video_frame = ttk.Frame(self.root, padding="10")
        self.video_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        right_frame = ttk.Frame(self.root, padding="10")
        right_frame.pack(side=tk.RIGHT, fill=tk.Y)

        ttk.Label(top_frame, text="Select Subject:").pack(side=tk.LEFT, padx=(0, 5))
        self.subject_combobox = ttk.Combobox(top_frame, state="readonly")
        self.subject_combobox.pack(side=tk.LEFT, padx=5)
        self.populate_subjects()
        
        self.start_button = ttk.Button(top_frame, text="Start Camera", command=self.start_camera)
        self.start_button.pack(side=tk.LEFT, padx=5)

        self.stop_button = ttk.Button(top_frame, text="Stop Camera", command=self.stop_camera, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(top_frame, text="Save & Exit", command=self.on_closing).pack(side=tk.RIGHT, padx=5)


        self.video_label = ttk.Label(self.video_frame)
        self.video_label.pack(expand=True)
 
        ttk.Label(right_frame, text="Attendance Status", font=("Helvetica", 12, "bold")).pack(pady=(0, 10))
        self.tree = ttk.Treeview(right_frame, columns=("Name", "Status"), show="headings")
        self.tree.heading("Name", text="Name")
        self.tree.heading("Status", text="Status")
        self.tree.column("Name", width=150)
        self.tree.column("Status", width=80, anchor=tk.CENTER)
        self.tree.pack(fill=tk.BOTH, expand=True)

    def populate_subjects(self):
        subjects = [f.replace('.csv', '') for f in os.listdir(SUBJECTS_DIR) if f.endswith('.csv')]
        subjects.append("--- Create New Subject ---")
        self.subject_combobox['values'] = subjects
        if len(subjects) > 1:
            self.subject_combobox.current(0)
            
    def standardize_image_formats(self, target_ext=".jpg"):
        allowed_exts = {".jpg", ".jpeg", ".png"}
        for filename in os.listdir(KNOWN_FACES_DIR):
            name, ext = os.path.splitext(filename)
            if ext.lower() not in allowed_exts:
                file_path = os.path.join(KNOWN_FACES_DIR, filename)
                image = cv2.imread(file_path)
                if image is not None:
                    new_filename = name + target_ext
                    new_file_path = os.path.join(KNOWN_FACES_DIR, new_filename)
                    cv2.imwrite(new_file_path, image)
                    os.remove(file_path)

    def load_known_faces(self):
        for filename in os.listdir(KNOWN_FACES_DIR):
            if filename.endswith((".jpg", ".png", ".jpeg")):
                image_path = os.path.join(KNOWN_FACES_DIR, filename)
                image = face_recognition.load_image_file(image_path)
                encodings = face_recognition.face_encodings(image)
                if encodings:
                    self.known_encodings.append(encodings[0])
                    self.known_names.append(os.path.splitext(filename)[0])
        if not self.known_encodings:
            messagebox.showwarning("Warning", f"No faces found in '{KNOWN_FACES_DIR}'. Please add student images.")
    
    def load_roster(self):
        self.subject_name = self.subject_combobox.get()
        
        if self.subject_name == "--- Create New Subject ---":
            self.subject_name = simpledialog.askstring("New Subject", "Enter the name for the new subject:")
            if not self.subject_name: return False # User cancelled
            self.populate_subjects()
            self.subject_combobox.set(self.subject_name)

        roster_filename = os.path.join(SUBJECTS_DIR, f"{self.subject_name}.csv")

        try:
            self.roster_df = pd.read_csv(roster_filename)
        except FileNotFoundError:
            names = [os.path.splitext(f)[0] for f in os.listdir(KNOWN_FACES_DIR) if f.endswith((".jpg", ".png", ".jpeg"))]
            if not names:
                messagebox.showerror("Error", f"'{KNOWN_FACES_DIR}' is empty. Cannot create a roster.")
                return False
            self.roster_df = pd.DataFrame(names, columns=['Name'])
            self.roster_df.to_csv(roster_filename, index=False)
        
        if self.date_col_name not in self.roster_df.columns:
            self.roster_df[self.date_col_name] = 'A'
        
        self.update_attendance_list()
        return True

    def update_attendance_list(self):
 
        for item in self.tree.get_children():
            self.tree.delete(item)

        for index, row in self.roster_df.iterrows():
            status = row.get(self.date_col_name, 'A')
            self.tree.insert("", "end", values=(row['Name'], status))
            
    def start_camera(self):
        if not self.load_roster(): return

        self.is_camera_running = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.subject_combobox.config(state=tk.DISABLED)
        
        self.video_thread = threading.Thread(target=self.video_loop, daemon=True)
        self.video_thread.start()

    def stop_camera(self):
        self.is_camera_running = False
        if self.video_thread:
            self.video_thread.join(timeout=1) 
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.subject_combobox.config(state=tk.NORMAL)
        self.video_label.config(image='')

    def video_loop(self):
        self.cap = cv2.VideoCapture(0)
        while self.is_camera_running:
            ret, frame = self.cap.read()
            if not ret: break

            frame = cv2.flip(frame, 1)
            self.process_frame(frame)
            
    
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb_frame)
            imgtk = ImageTk.PhotoImage(image=img)
            
 
            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)
        
        if self.cap:
            self.cap.release()

    def process_frame(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        ih, iw, _ = frame.shape
        results = self.face_mesh.process(rgb_frame)

        if results.multi_face_landmarks:
            for face_landmarks in results.multi_face_landmarks:
                x_coords = [lm.x for lm in face_landmarks.landmark]
                y_coords = [lm.y for lm in face_landmarks.landmark]
                left, top = int(min(x_coords) * iw), int(min(y_coords) * ih)
                right, bottom = int(max(x_coords) * iw), int(max(y_coords) * ih)
                face_location = (top, right, bottom, left)

                face_encodings = face_recognition.face_encodings(rgb_frame, [face_location])
                name = "Unknown"
                if face_encodings:
                    matches = face_recognition.compare_faces(self.known_encodings, face_encodings[0], tolerance=0.5)
                    if True in matches:
                        first_match_index = matches.index(True)
                        name = self.known_names[first_match_index]
                
                if name in self.roster_df['Name'].values:
                    current_status = self.roster_df.loc[self.roster_df['Name'] == name, self.date_col_name].values[0]
                    
                    if current_status != 'P':
                        if self.liveness_check(name, face_landmarks, iw, ih):
                            self.mark_present(name)
                    
                    color = (0, 255, 0) if current_status == 'P' else (0, 0, 255)
                    cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                    cv2.putText(frame, f"{name} ({current_status})", (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                
                else: # Handle Unknown or non-roster faces
                    cv2.rectangle(frame, (left, top), (right, bottom), (255, 0, 0), 2)
                    cv2.putText(frame, "Unknown", (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)


    def liveness_check(self, name, face_landmarks, iw, ih):
        if self.liveness_confirmed_for.get(name):
            return True

        left_eye_landmarks = [face_landmarks.landmark[i] for i in [362, 385, 387, 263, 373, 380]]
        right_eye_landmarks = [face_landmarks.landmark[i] for i in [33, 160, 158, 133, 153, 144]]
        left_eye = [(int(p.x * iw), int(p.y * ih)) for p in left_eye_landmarks]
        right_eye = [(int(p.x * iw), int(p.y * ih)) for p in right_eye_landmarks]
        
        avg_ear = (self.calculate_ear(left_eye) + self.calculate_ear(right_eye)) / 2.0

        if avg_ear < self.EAR_THRESHOLD:
            self.BLINK_FRAME_COUNT += 1
        else:
            if self.BLINK_FRAME_COUNT >= self.CONSECUTIVE_FRAMES:
                self.liveness_confirmed_for[name] = True
                self.BLINK_FRAME_COUNT = 0
                return True
            self.BLINK_FRAME_COUNT = 0
        return False

    def calculate_ear(self, eye):
        A = dist.euclidean(eye[1], eye[5])
        B = dist.euclidean(eye[2], eye[4])
        C = dist.euclidean(eye[0], eye[3])
        return (A + B) / (2.0 * C)

    def mark_present(self, name):
        current_status = self.roster_df.loc[self.roster_df['Name'] == name, self.date_col_name].values[0]
        if current_status != 'P':
            self.roster_df.loc[self.roster_df['Name'] == name, self.date_col_name] = 'P'
            print(f"✅ Marked {name} as PRESENT for {self.date_col_name}")
            self.root.after(0, self.update_attendance_list) 

    def on_closing(self):
        if self.is_camera_running:
            self.stop_camera()
        
        if self.roster_df is not None and self.subject_name:
            roster_filename = os.path.join(SUBJECTS_DIR, f"{self.subject_name}.csv")
            self.roster_df.to_csv(roster_filename, index=False)
            print(f"✅ Attendance roster saved to '{roster_filename}'")
        
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = AttendanceApp(root)
    root.mainloop()