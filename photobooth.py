import tkinter as tk
from tkinter import messagebox
import cv2
from PIL import Image, ImageTk
import os
import time

class PhotoboothApp:
    def __init__(self, window):
        self.window = window
        self.window.title("Custom DIY Photobooth")
        
        # Configure overall window theme (sleek dark mode for photobooths)
        self.window.configure(bg="#121212")
        self.window.geometry("1024x768") # Default startup size
        
        # Create a directory to save photos if it doesn't exist
        self.save_dir = "photobooth_photos"
        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)

        # State management variables
        self.is_fullscreen = False
        self.state = "idle" # "idle", "countdown", "flash", "preview"
        self.countdown_seconds = 3
        self.current_countdown = 3
        self.captured_image = None
        
        # Multi-shot and GIF variables
        self.total_photos = 3
        self.current_photo_count = 0
        self.session_images = [None, None, None] # Holds cv2 frames
        self.retake_index = None # Tracks if a specific photo is being retaken
        
        # Initialize camera (0 is usually your laptop's built-in webcam)
        self.camera_index = 0
        self.cap = cv2.VideoCapture(self.camera_index)
        
        # Set resolution of the preview stream
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        if not self.cap.isOpened():
            messagebox.showerror("Camera Error", "Could not access webcam. Please check connection.")

        # Set up Keybindings for easy operation on your laptop keyboard
        self.window.bind("<f>", self.toggle_fullscreen)
        self.window.bind("<Escape>", self.exit_fullscreen)
        self.window.bind("<space>", lambda event: self.start_countdown())

        # Build UI Elements
        self.build_ui()
        
        # Start the video stream update loop
        self.update_video_stream()

    def build_ui(self):
        """Creates the graphical elements of the photobooth interface."""
        
        # Grid weight configuration to make UI responsive & look good on any screen size/ratio
        self.window.columnconfigure(0, weight=1)
        self.window.rowconfigure(0, weight=1)
        
        # Main Canvas Container: Holds camera frames, countdowns, and buttons
        self.main_container = tk.Frame(self.window, bg="#121212")
        self.main_container.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        self.main_container.columnconfigure(0, weight=1)
        self.main_container.rowconfigure(0, weight=1) # Video Area
        self.main_container.rowconfigure(1, weight=0) # Controls Area

        # Create a frame specifically for the live camera display
        self.view_frame = tk.Frame(self.main_container, bg="#1c1c1e", bd=2, relief="groove")
        self.view_frame.grid(row=0, column=0, sticky="nsew")
        self.view_frame.columnconfigure(0, weight=1)
        self.view_frame.rowconfigure(0, weight=1)

        # 1. Video Label - Displays webcam or captured static photo
        self.video_label = tk.Label(self.view_frame, bg="#1c1c1e")
        self.video_label.grid(row=0, column=0, sticky="nsew")

        # 3. Flashing/Shutter Layer (Hidden initially)
        self.flash_frame = tk.Frame(self.view_frame, bg="#FFFFFF")
        
        # 4. Control Bar - Bottom buttons
        self.control_bar = tk.Frame(self.main_container, bg="#121212", pady=20)
        self.control_bar.grid(row=1, column=0, sticky="ew")
        self.control_bar.columnconfigure(0, weight=1)
        self.control_bar.columnconfigure(1, weight=1)

        # Large friendly trigger button for guests on iPad
        self.capture_btn = tk.Button(
            self.control_bar,
            text="📸 START PHOTOBOOTH",
            font=("Helvetica", 24, "bold"),
            bg="#00D2C4",
            fg="#FFFFFF",
            activebackground="#00B8AC",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=40,
            pady=15,
            command=self.start_countdown
        )
        self.capture_btn.grid(row=0, column=0, columnspan=2, pady=10)

        # Interactive tips/instructions for setup operator
        self.operator_tips = tk.Label(
            self.control_bar,
            text="Keyboard Shortcuts:  [F] Fullscreen Toggle  |  [Esc] Exit Fullscreen  |  [Space] Trigger Camera",
            font=("Helvetica", 10, "italic"),
            fg="#8E8E93",
            bg="#121212"
        )
        self.operator_tips.grid(row=1, column=0, columnspan=2, pady=(10, 0))

        # 5. Review Screen Layer (Hidden initially)
        self.build_review_screen()

    def build_review_screen(self):
        """Creates the gallery screen to review and retake photos before making a GIF."""
        self.review_frame = tk.Frame(self.main_container, bg="#121212")
        self.review_frame.grid(row=0, column=0, rowspan=2, sticky="nsew") # Overlays everything
        
        self.review_frame.columnconfigure((0, 1, 2), weight=1)
        self.review_frame.rowconfigure(0, weight=0)
        self.review_frame.rowconfigure(1, weight=1)
        self.review_frame.rowconfigure(2, weight=0)

        # Title
        tk.Label(
            self.review_frame, 
            text="Review Your Photos", 
            font=("Helvetica", 36, "bold"), 
            bg="#121212", 
            fg="#FFFFFF"
        ).grid(row=0, column=0, columnspan=3, pady=30)

        self.thumb_labels = []
        for i in range(3):
            col_frame = tk.Frame(self.review_frame, bg="#121212")
            col_frame.grid(row=1, column=i, sticky="nsew", padx=15)
            
            lbl = tk.Label(col_frame, bg="#1c1c1e")
            lbl.pack(expand=True, fill="both")
            self.thumb_labels.append(lbl)
            
            btn = tk.Button(
                col_frame, 
                text="🔄 Retake This Photo", 
                font=("Helvetica", 16, "bold"), 
                bg="#FF453A", 
                fg="#FFFFFF",
                activebackground="#D70015",
                activeforeground="#FFFFFF",
                relief="flat",
                pady=10,
                command=lambda idx=i: self.start_retake(idx)
            )
            btn.pack(pady=20, fill="x")

        self.confirm_btn = tk.Button(
            self.review_frame, 
            text="✨ ALL GOOD! MAKE MY GIF ✨", 
            font=("Helvetica", 24, "bold"), 
            bg="#30D158", 
            fg="#FFFFFF",
            activebackground="#28CD41",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=40,
            pady=20,
            command=self.generate_gif
        )
        self.confirm_btn.grid(row=2, column=0, columnspan=3, pady=40)
        
        # Hide it initially
        self.review_frame.grid_remove()

    def update_video_stream(self):
        """Constantly pulls frames from the webcam to show a live mirror preview to guests."""
        if self.state in ["idle", "countdown", "preview"]:
            if self.state == "preview" and self.captured_image is not None:
                # Show the static image we just took instead of live feed
                frame = self.captured_image.copy()
            else:
                ret, frame = self.cap.read()
                if not ret:
                    self.window.after(33, self.update_video_stream)
                    return
                # Mirror the frame horizontally so guests frame themselves intuitively
                frame = cv2.flip(frame, 1)

            # Draw hollow/outlined text directly over the video frame so it doesn't block the view
            if self.state == "idle":
                frame = self.add_overlay_text(frame, "TAP TO START!", scale=2.0, thickness=5)
            elif self.state == "countdown":
                frame = self.add_overlay_text(frame, str(self.current_countdown), scale=8.0, thickness=15, color=(10, 214, 255))
            elif self.state == "preview":
                frame = self.add_overlay_text(frame, "Looking Great!", scale=2.5, thickness=6, color=(48, 209, 88))

            # Resize keeping aspect ratio dynamically depending on window dimensions
            self.display_frame(frame)
        
        # Schedule next update in 33ms (~30 FPS)
        self.window.after(33, self.update_video_stream)

    def add_overlay_text(self, frame, text, scale=2.0, thickness=4, color=(255, 255, 255)):
        """Draws hollow/outlined text directly onto the OpenCV frame."""
        font = cv2.FONT_HERSHEY_DUPLEX
        text_size = cv2.getTextSize(text, font, scale, thickness)[0]
        text_x = (frame.shape[1] - text_size[0]) // 2
        text_y = (frame.shape[0] + text_size[1]) // 2
        
        # Draw thick black outline for visibility/transparency effect
        cv2.putText(frame, text, (text_x, text_y), font, scale, (0, 0, 0), thickness + 6, cv2.LINE_AA)
        # Draw inner color
        cv2.putText(frame, text, (text_x, text_y), font, scale, color, thickness, cv2.LINE_AA)
        return frame

    def display_frame(self, frame):
        """Formats and fits an OpenCV BGR frame correctly inside the Tkinter UI."""
        # Get frame dimensions
        height, width, _ = frame.shape
        
        # Get parent container size
        canvas_width = self.view_frame.winfo_width()
        canvas_height = self.view_frame.winfo_height()
        
        if canvas_width > 100 and canvas_height > 100:
            # Maintain aspect ratio math
            ratio = min(canvas_width/width, canvas_height/height)
            new_w = int(width * ratio)
            new_h = int(height * ratio)
            
            # Convert color space from OpenCV (BGR) to PIL (RGB)
            cv2_img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(cv2_img)
            
            # Resize image
            resized_img = pil_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            
            # Convert to TK format and render
            tk_img = ImageTk.PhotoImage(image=resized_img)
            self.video_label.imgtk = tk_img
            self.video_label.configure(image=tk_img)

    def toggle_fullscreen(self, event=None):
        """Pops the app into borderless fullscreen — great for launching on the iPad screen."""
        self.is_fullscreen = not self.is_fullscreen
        self.window.attributes("-fullscreen", self.is_fullscreen)
        return "break"

    def exit_fullscreen(self, event=None):
        """Allows escaping fullscreen cleanly using the escape key on your laptop."""
        self.is_fullscreen = False
        self.window.attributes("-fullscreen", False)
        return "break"

    def start_countdown(self):
        """Locks UI and initiates visual timer countdown for normal sequence."""
        if self.state not in ["idle"]:
            return
            
        self.current_photo_count = 0
        self.session_images = [None, None, None]
        self.retake_index = None
        self.capture_btn.config(state="disabled", bg="#3a3a3c")
        
        self.initiate_countdown()

    def start_retake(self, index):
        """Starts a countdown specifically to replace one photo."""
        self.retake_index = index
        self.review_frame.grid_remove() # Hide the review screen
        self.initiate_countdown()

    def initiate_countdown(self):
        """Sets up the state and timer loop."""
        self.state = "countdown"
        self.current_countdown = self.countdown_seconds
        # Start timer loop
        self.window.after(1000, self.next_countdown_step)

    def next_countdown_step(self):
        """Calculates and updates countdown steps progressively."""
        self.current_countdown -= 1
        if self.current_countdown > 0:
            self.window.after(1000, self.next_countdown_step)
        else:
            self.trigger_capture()

    def trigger_capture(self):
        """Handles high-speed capture logic, flash animations, and DSLR triggers."""
        self.state = "flash"
        
        # Display simulated camera flash overlay instantly
        self.flash_frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.window.update_idletasks()
        
        # --- CAMERA HARDWARE INGESTION ROUTINE ---
        # 1. Grab final webcam frame to use as immediate feedback / fallback
        ret, frame = self.cap.read()
        if ret:
            # Create standard landscape capture
            self.captured_image = cv2.flip(frame, 1)
            
            # Store in session array depending on normal flow vs retake flow
            if self.retake_index is not None:
                self.session_images[self.retake_index] = self.captured_image
            else:
                self.session_images[self.current_photo_count] = self.captured_image
                self.current_photo_count += 1
        
        # 2. [DEVELOPER PLACEHOLDER]: Fire Canon EOS over GPhoto2/EDSDK
        self.trigger_canon_eos()
        
        # Slowly fade out the visual camera flash
        self.window.after(150, self.remove_flash)

    def trigger_canon_eos(self):
        """
        Placeholder function for Canon DSLR integration.
        We will inject the gphoto2 capture workflow here.
        """
        print("[System Log]: Canon Shutter Command Fired (Simulated)")

    def remove_flash(self):
        """Hides flash frame and transitions screen into capture presentation mode."""
        self.flash_frame.place_forget()
        self.state = "preview"
        
        # Wait on preview screen for 2 seconds, then route appropriately
        self.window.after(2000, self.post_preview_routing)

    def post_preview_routing(self):
        """Decides whether to take the next photo or show the review screen."""
        if self.retake_index is not None:
            # We just retook a photo, return directly to the review gallery
            self.retake_index = None
            self.show_review_screen()
        elif self.current_photo_count < self.total_photos:
            # Start next countdown in the sequence automatically
            self.initiate_countdown()
        else:
            # All 3 photos taken, show the gallery review
            self.show_review_screen()

    def show_review_screen(self):
        """Displays the gallery of taken photos for the user to confirm or retake."""
        self.state = "review"
        self.review_frame.grid() # Reveal the gallery overlay
        
        # Populate the 3 frames with the captured photos
        for i, img_cv2 in enumerate(self.session_images):
            if img_cv2 is not None:
                # Convert OpenCV BGR to PIL RGB
                cv2_img_rgb = cv2.cvtColor(img_cv2, cv2.COLOR_BGR2RGB)
                pil_img = Image.fromarray(cv2_img_rgb)
                
                # Resize for the thumbnail gallery
                pil_img.thumbnail((400, 300), Image.Resampling.LANCZOS)
                tk_img = ImageTk.PhotoImage(image=pil_img)
                
                self.thumb_labels[i].imgtk = tk_img
                self.thumb_labels[i].configure(image=tk_img)

    def generate_gif(self):
        """Saves individual JPGs and combines them into an animated GIF upon confirmation."""
        self.confirm_btn.configure(text="Generating Files...", state="disabled")
        self.window.update_idletasks()
        
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        pil_images_for_gif = []
        
        # Process and save all 3 finalized images
        for i, img_cv2 in enumerate(self.session_images):
            if img_cv2 is not None:
                # Save Individual JPG
                photo_filename = os.path.join(self.save_dir, f"photo_{timestamp}_{i+1}.jpg")
                cv2.imwrite(photo_filename, img_cv2)
                
                # Prep for GIF
                cv2_img_rgb = cv2.cvtColor(img_cv2, cv2.COLOR_BGR2RGB)
                pil_images_for_gif.append(Image.fromarray(cv2_img_rgb))
        
        # Generate the animated GIF
        if pil_images_for_gif:
            gif_filename = os.path.join(self.save_dir, f"photobooth_{timestamp}.gif")
            pil_images_for_gif[0].save(
                gif_filename,
                save_all=True,
                append_images=pil_images_for_gif[1:],
                duration=500, # 500ms per frame
                loop=0 # loop infinitely
            )
            
        self.confirm_btn.configure(text="✨ GIF Saved! ✨", bg="#30D158")
        
        # Schedule return back to standby system mode
        self.window.after(3000, self.reset_to_idle)

    def reset_to_idle(self):
        """Restores systems back to readiness for next guests."""
        self.review_frame.grid_remove() # Hide gallery screen
        self.confirm_btn.configure(text="✨ ALL GOOD! MAKE MY GIF ✨", state="normal", bg="#30D158")
        
        self.state = "idle"
        self.capture_btn.config(state="normal", bg="#00D2C4")
        
        self.current_photo_count = 0
        self.session_images = [None, None, None]

    def __del__(self):
        """Ensures camera hardware is safely disengaged when app closes."""
        if hasattr(self, 'cap') and self.cap.isOpened():
            self.cap.release()

if __name__ == "__main__":
    # Initialize UI loop
    root = tk.Tk()
    app = PhotoboothApp(root)
    root.mainloop()