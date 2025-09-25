import cv2
import mediapipe as mp
import pyautogui
import math
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import screen_brightness_control as sbc

# Get screen size
screen_width, screen_height = pyautogui.size()

# Initialize MediaPipe Hands
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    model_complexity=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
    max_num_hands=1  # Single-hand control
)

# Initialize OpenCV Video Capture
cap = cv2.VideoCapture(0)
mp_draw = mp.solutions.drawing_utils

# Click state flags
right_click_done = False  # Prevents continuous right clicks
double_click_done = False  # Prevents continuous double clicks
left_click_done = False  # Prevents continuous left clicks

# Volume Control Setup
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(
    IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(interface, POINTER(IAudioEndpointVolume))

# Function to calculate distance
def distance(point1, point2):
    return math.sqrt((point1.x - point2.x) ** 2 + (point1.y - point2.y) ** 2)

previous_x, previous_y = None, None  # Store previous cursor position

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)  # Mirror effect for better usability
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    processed = hands.process(frame_rgb)

    if processed.multi_hand_landmarks:
        for hand_landmarks in processed.multi_hand_landmarks:
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            # Get key landmarks
            index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
            index_mcp = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_MCP]
            middle_tip = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
            ring_tip = hand_landmarks.landmark[mp_hands.HandLandmark.RING_FINGER_TIP]
            pinky_tip = hand_landmarks.landmark[mp_hands.HandLandmark.PINKY_TIP]
            thumb_tip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]

            # Determine if only the index finger is raised
            is_index_raised = index_tip.y < index_mcp.y
            is_middle_raised = middle_tip.y < index_mcp.y
            is_ring_raised = ring_tip.y < index_mcp.y
            is_pinky_raised = pinky_tip.y < index_mcp.y
            is_thumb_closed = thumb_tip.y > index_mcp.y

            # Move cursor ONLY if the index finger is raised ALONE
            if is_index_raised and not (is_middle_raised or is_ring_raised or is_pinky_raised or not is_thumb_closed):
                x = int(index_tip.x * screen_width)
                y = int(index_tip.y * screen_height)
                pyautogui.moveTo(x, y, duration=0.1)
                previous_x, previous_y = x, y
            else:
                if previous_x is not None and previous_y is not None:
                    pyautogui.moveTo(previous_x, previous_y)

            # Double Click (Index + Middle)
            if is_index_raised and is_middle_raised and not is_ring_raised and not is_pinky_raised:
                if not double_click_done:
                    pyautogui.doubleClick()
                    double_click_done = True
            else:
                double_click_done = False

            # Right Click (Index + Middle + Ring)
            if is_index_raised and is_middle_raised and is_ring_raised and not is_pinky_raised:
                if not right_click_done:
                    pyautogui.rightClick()
                    right_click_done = True
            else:
                right_click_done = False

            # Left Click (Index + Thumb)
            if is_index_raised and not is_middle_raised and not is_ring_raised and not is_pinky_raised and not is_thumb_closed:
                if not left_click_done:
                    pyautogui.click()
                    left_click_done = True
            else:
                left_click_done = False

            # Brightness & Volume Control Using 4 Finger Gesture (Thumb Closed)
            if is_index_raised and is_middle_raised and is_ring_raised and is_pinky_raised and is_thumb_closed:
                dx = index_tip.x - middle_tip.x
                dy = index_tip.y - middle_tip.y
                
                # Brightness Control (Vertical movement)
                if abs(dy) > abs(dx):
                    current_brightness = sbc.get_brightness()[0]
                    new_brightness = min(max(current_brightness + (-dy * 50), 0), 100)
                    sbc.set_brightness(int(new_brightness))
                
                # Volume Control (Horizontal movement)
                else:
                    current_volume = volume.GetMasterVolumeLevelScalar()
                    new_volume = min(max(current_volume + (dx * 0.05), 0.0), 1.0)
                    volume.SetMasterVolumeLevelScalar(new_volume, None)
    
    # Show frame
    cv2.imshow('Gesture Mouse', frame)

    # Press 'q' to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Release resources
cap.release()
cv2.destroyAllWindows()
