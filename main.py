from datetime import datetime
import json
import hashlib
import secrets
import hmac
import os
import tempfile

PROFILE_FILE = "studyos_profiles.json"
TASK_FILE = "studyos_tasks.json"
PROFILE_FILE_SAFE_TO_WRITE = True
TASK_FILE_SAFE_TO_WRITE = True

# ==========================================
# StudyOS - Configuration
# ==========================================

SUBJECTS = [
    "Physics", "Chemistry", "Mathematics", "Biology", "Computer Science",
    "History", "Geography", "English Literature", "Economics", "Psychology", "Other"
]
DIFFICULTIES = ["Easy", "Medium", "Hard"]


# ==========================================
# Task creation and validation
# ==========================================

def create_tasks():
    tasks = []

    while True:
        task_name = input("Enter a study task (or type 'done' to finish): ").strip()

        if task_name.lower() == "done":
            break
        if not task_name:
            print("Task cannot be empty. Please enter a valid task.")
            continue

        print("Select a subject for this task:")
        for number, subject in enumerate(SUBJECTS, start=1):
            print(number, "-", subject)

        subject_choice = input("Enter the number corresponding to the subject: ")
        if not subject_choice.isdigit() or not (1 <= int(subject_choice) <= len(SUBJECTS)):
            print("Invalid choice. Please select a valid subject number.")
            continue
        selected_subject = SUBJECTS[int(subject_choice) - 1]



        print("Select a difficulty level for this task:")
        for number, difficulty in enumerate(DIFFICULTIES, start=1):
            print(number, "-", difficulty)

        difficulty_choice = input("Enter difficulty level (1-3): ")
        if not difficulty_choice.isdigit() or not (1 <= int(difficulty_choice) <= len(DIFFICULTIES)):
            print("Invalid choice. Please select a valid difficulty level.")
            continue
        selected_difficulty = DIFFICULTIES[int(difficulty_choice) - 1]



        estimated_time_input = input("Enter the estimated time to complete this task (in minutes): ")
        if not estimated_time_input.isdigit() or int(estimated_time_input) <= 0:
            print("Estimated time must be a positive number. Please enter a valid time.")
            continue
        estimated_time = int(estimated_time_input)

        while True:
            deadline = input("Enter the deadline (DD-MM-YYYY): ")
            try:
                deadline_date = datetime.strptime(deadline, "%d-%m-%Y").date()
                days_remaining = (deadline_date - datetime.today().date()).days
                if days_remaining < 0:
                    deadline_status = "Overdue"
                    print("The deadline has already passed.")
                elif days_remaining == 0:
                    deadline_status = "Due Today"
                    print("The deadline is today!")
                else:
                    deadline_status = "Upcoming"
                    print(f"Days remaining until the deadline: {days_remaining} days")
                break
            except ValueError:
                print("Invalid date! Please enter the date in DD-MM-YYYY format.")

        tasks.append({
            "task": task_name,
            "subject": selected_subject,
            "difficulty": selected_difficulty,
            "time": estimated_time,
            "deadline": deadline,
            "days_remaining": days_remaining,
            "deadline_status": deadline_status,
            "completed": False
        })

    return tasks


# ==========================================
# Task status and display functions
# ==========================================



def save_tasks(tasks, filename=None):
    global TASK_FILE_SAFE_TO_WRITE

    if filename is None:
        filename = TASK_FILE

    is_active_file = (
        os.path.abspath(filename) == os.path.abspath(TASK_FILE)
    )

    if is_active_file and not TASK_FILE_SAFE_TO_WRITE:
        print("Saving blocked: The existing task file needs to be checked.")
        return False

    temp_filename = None

    try:
        directory = os.path.dirname(os.path.abspath(filename))

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=directory,
            delete=False
        ) as temp_file:

            temp_filename = temp_file.name

            json.dump(tasks, temp_file, indent=4)
            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.replace(temp_filename, filename)
        temp_filename = None

        print("Tasks saved successfully!")
        return True

    except (OSError, TypeError, ValueError) as error:
        print(f"Error saving tasks: {error}")
        return False

    finally:
        if temp_filename and os.path.exists(temp_filename):
            try:
                os.remove(temp_filename)
            except OSError:
                pass


def load_tasks(filename=None):
    global TASK_FILE_SAFE_TO_WRITE

    if filename is None:
        filename = TASK_FILE

    is_active_file = (
        os.path.abspath(filename) == os.path.abspath(TASK_FILE)
    )

    if is_active_file:
        TASK_FILE_SAFE_TO_WRITE = True

    try:
        with open(filename, "r", encoding="utf-8") as file:
            tasks = json.load(file)

        if not isinstance(tasks, list):
            raise ValueError("Task file must contain a list.")

        today = datetime.now().date()

        for task in tasks:

            if not isinstance(task, dict):
                raise ValueError("Invalid task entry.")

            required_fields = [
                "task", "subject", "difficulty",
                "time", "deadline", "completed"
            ]

            if not all(field in task for field in required_fields):
                raise ValueError("A task is missing required information.")

            if not isinstance(task["task"], str) or not task["task"].strip():
                raise ValueError("Invalid task name.")

            if task["subject"] not in SUBJECTS:
                raise ValueError("Invalid task subject.")

            if task["difficulty"] not in DIFFICULTIES:
                raise ValueError("Invalid task difficulty.")

            if (
                not isinstance(task["time"], int) or
                isinstance(task["time"], bool) or
                task["time"] <= 0
            ):
                raise ValueError("Invalid estimated task time.")

            if not isinstance(task["completed"], bool):
                raise ValueError("Invalid task completion status.")

            deadline = datetime.strptime(
                task["deadline"],
                "%d-%m-%Y"
            ).date()

            task["days_remaining"] = (deadline - today).days

            if task["days_remaining"] < 0:
                task["deadline_status"] = "Overdue"
            elif task["days_remaining"] == 0:
                task["deadline_status"] = "Due Today"
            else:
                task["deadline_status"] = "Upcoming"

        print("Saved tasks loaded successfully!")
        return tasks

    except FileNotFoundError:
        print("No saved tasks found. Starting fresh.")
        return []

    except json.JSONDecodeError:
        if is_active_file:
            TASK_FILE_SAFE_TO_WRITE = False

        print("Saved tasks file is corrupted or invalid.")
        print("Saving is disabled to protect your existing data.")
        return []

    except (ValueError, KeyError, TypeError) as error:
        if is_active_file:
            TASK_FILE_SAFE_TO_WRITE = False

        print("Saved task information is invalid.")
        print("Error:", error)
        print("Saving is disabled to protect your existing data.")
        return []

    except OSError as error:
        if is_active_file:
            TASK_FILE_SAFE_TO_WRITE = False

        print("Unable to read saved tasks:", error)
        print("Saving is disabled until the file can be checked.")
        return []

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    ).hex()

    return salt, password_hash


def verify_password(password, salt, stored_hash):
    _, new_hash = hash_password(password, salt)

    return hmac.compare_digest(new_hash, stored_hash)



def load_profiles():
    global PROFILE_FILE_SAFE_TO_WRITE

    PROFILE_FILE_SAFE_TO_WRITE = True

    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as file:
            profiles = json.load(file)

        if not isinstance(profiles, list):
            PROFILE_FILE_SAFE_TO_WRITE = False
            print("Profile file has an invalid structure.")
            return []

        valid_profiles = []

        for profile in profiles:

            if not isinstance(profile, dict):
                continue

            required_fields = [
                "username",
                "full_name",
                "salt",
                "password_hash"
            ]

            if not all(field in profile for field in required_fields):
                continue

            if not all(
                isinstance(profile[field], str) and profile[field].strip()
                for field in required_fields
            ):
                continue

            valid_profiles.append(profile)

        if len(valid_profiles) != len(profiles):
            PROFILE_FILE_SAFE_TO_WRITE = False
            print("Warning: Invalid profile entries were ignored.")
            print("Profile saving is disabled to protect existing data.")

        print("Profiles loaded successfully!")
        return valid_profiles

    except FileNotFoundError:
        print("No existing profiles found. Starting fresh.")
        return []

    except json.JSONDecodeError:
        PROFILE_FILE_SAFE_TO_WRITE = False
        print("Profile file is corrupted or invalid.")
        return []

    except OSError as error:
        PROFILE_FILE_SAFE_TO_WRITE = False
        print("Unable to read profiles:", error)
        return []




def save_profiles(profiles):
    global PROFILE_FILE_SAFE_TO_WRITE

    if not PROFILE_FILE_SAFE_TO_WRITE:
        print("Saving blocked: The existing profile file needs to be checked.")
        return False

    temp_filename = None

    try:
        directory = os.path.dirname(os.path.abspath(PROFILE_FILE))

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=directory,
            delete=False
        ) as temp_file:

            temp_filename = temp_file.name

            json.dump(profiles, temp_file, indent=4)
            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.replace(temp_filename, PROFILE_FILE)
        temp_filename = None

        print("Profiles saved successfully!")
        return True

    except (OSError, TypeError, ValueError) as error:
        print(f"Error saving profiles: {error}")
        return False

    finally:
        if temp_filename and os.path.exists(temp_filename):
            try:
                os.remove(temp_filename)
            except OSError:
                pass


def register_user(profiles):

    print("\n========== CREATE NEW PROFILE ==========")

    username = input("Create a username: ").strip()

    if not username:
        print("Username cannot be empty.")
        return

    if any(
        profile["username"].lower() == username.lower()
        for profile in profiles
    ):
        print("Username already exists. Choose another.")
        return

    full_name = input("Enter your full name: ").strip()

    if not full_name:
        print("Full name cannot be empty.")
        return

    password = input("Create a password: ")

    if len(password) < 8:
        print("Password must contain at least 8 characters.")
        return

    confirm_password = input("Confirm your password: ")

    if password != confirm_password:
        print("Passwords do not match.")
        return

    salt, password_hash = hash_password(password)

    new_profile = {
        "username": username,
        "full_name": full_name,
        "salt": salt,
        "password_hash": password_hash
    }

    profiles.append(new_profile)

    if save_profiles(profiles):
        print("Profile created successfully!")

    else:
        profiles.pop()
        print("Profile creation failed. No profile was added.")


def login_user(profiles):

    print("\n========== STUDYOS LOGIN ==========")

    username = input("Enter your username: ").strip()

    for profile in profiles:

        if profile["username"].lower() == username.lower():

            password = input("Enter your password: ")

            try:
                if verify_password(
                    password,
                    profile["salt"],
                    profile["password_hash"]
                ):

                    print("\nLogin successful!")
                    print("Welcome,", profile["full_name"])

                    return profile

            except (TypeError, ValueError, AttributeError):
                print("This profile contains invalid authentication data.")
                return None

            print("Incorrect password.")
            return None

    print("Username not found.")
    return None

def profile_menu():
    profiles = load_profiles()

    while True:
        print("\n========== STUDYOS ==========")
        print("1. Create a new profile")
        print("2. Login")
        print("3. Exit")

        choice = input("Enter your choice (1-3): ").strip()

        if choice == "1":
            register_user(profiles)

        elif choice == "2":
            logged_in_user = login_user(profiles)

            if logged_in_user:
                return logged_in_user

        elif choice == "3":
            print("Thank you for using StudyOS!")
            return None

        else:
            print("Invalid choice. Please select 1, 2, or 3.")

def get_user_task_filename(profile):
    username = profile["username"].lower()

    user_id = hashlib.sha256(
        username.encode("utf-8")
    ).hexdigest()[:16]

    return f"studyos_tasks_{user_id}.json"

def migrate_legacy_tasks(profile):
    migration_file = "studyos_legacy_migration.txt"
    old_file = "studyos_tasks.json"

    # Prevent migration from running more than once.
    if os.path.exists(migration_file):
        return

    # Check whether the old task file exists.
    if not os.path.exists(old_file):
        return

    # Never overwrite an existing personal task file.
    if os.path.exists(TASK_FILE):
        print("\nYour personal task file already exists.")
        print("Legacy migration skipped to protect your existing tasks.")
        return

    print("\nExisting StudyOS tasks have been found.")

    print("These tasks will be transferred to your personal profile.")
    confirmation = input(f"Do these existing tasks belong to {profile['full_name']}? (yes/no): ").strip().lower()

    if confirmation != "yes":
        print("Migration cancelled. No changes were made.")
        return

    try:
        with open(old_file, "r") as file:
            old_tasks = json.load(file)

        if not isinstance(old_tasks, list):
            print("Legacy task file has an invalid format.")
            print("Migration cancelled.")
            return

    except (OSError, json.JSONDecodeError) as error:
        print("Unable to read the existing task file.")
        print("Error:", error)
        return

    # Save old tasks to the currently logged-in profile.
    if not save_tasks(old_tasks, TASK_FILE):
        print("Migration failed. Your original tasks remain untouched.")
        return

    # Record migration only after successful saving.
    try:
        with open(migration_file, "w") as file:
            file.write("Legacy tasks migrated successfully.")

        print("Existing tasks transferred successfully!")
        print("Your original task file has been preserved.")

    except OSError as error:
        print("Warning: Migration record could not be created.")
        print("Error:", error)
        print("Please do not run migration again until checked.")




def count_completed_tasks(tasks):
    return sum(task["completed"] for task in tasks)



def calculate_progress(tasks):
    if not tasks:
        return 0
    return (count_completed_tasks(tasks) / len(tasks)) * 100



def calculate_total_time(tasks):
    return sum(task["time"] for task in tasks)



def calculate_remaining_time(tasks):
    return sum(task["time"] for task in tasks if not task["completed"])



def calculate_completed_time(tasks):
    return sum(task["time"] for task in tasks if task["completed"])



def display_tasks(tasks):
    print("\nYour StudyOS task list:")
    for index, task in enumerate(tasks, start=1):
        print(
            index, "-", task["task"],
            "| Subject:", task["subject"],
            "| Difficulty:", task["difficulty"],
            "| Estimated Time:", task["time"], "minutes",
            "| Deadline:", task["deadline"],
            "| Days Remaining:", task["days_remaining"],
            "| Deadline Status:", task["deadline_status"],
            "| Completed:", task["completed"]
        )



def mark_completed_tasks(tasks):
    if not tasks:
        print("\nNo tasks available to mark as completed.")
        return

    pending_tasks = [
        (index, task)
        for index, task in enumerate(tasks)
        if not task["completed"]
    ]

    if not pending_tasks:
        print("\nAll tasks are already completed!")
        return

    print("\n========== PENDING TASKS ==========")

    for number, (original_index, task) in enumerate(pending_tasks, start=1):
        print(number, "-", task["task"], "| Subject:", task["subject"])

    while True:
        choice = input(
            "\nEnter a task number to complete (or type 'done'): "
        ).strip()

        if choice.lower() == "done":
            break

        if not choice.isdigit():
            print("Please enter a valid task number.")
            continue

        task_number = int(choice)

        if 1 <= task_number <= len(pending_tasks):
            original_index, task = pending_tasks[task_number - 1]

            tasks[original_index]["completed"] = True
            pending_tasks.pop(task_number - 1)

            print("Task marked as completed!")

            if not pending_tasks:
                print("All tasks are now completed!")
                break

        else:
            print("Invalid task number.")


# ==========================================
# Subject and difficulty analysis functions
# ==========================================

def analyze_subject_workload(tasks):
    workload = {}
    for task in tasks:
        subject = task["subject"]
        workload[subject] = workload.get(subject, 0) + task["time"]
    return workload



def analyze_subject_progress(tasks):
    progress = {}
    for task in tasks:
        subject = task["subject"]
        if subject not in progress:
            progress[subject] = {"completed": 0, "total": 0}
        progress[subject]["total"] += 1
        if task["completed"]:
            progress[subject]["completed"] += 1
    return progress



def analyze_difficult_subjects(tasks):
    hard_counts = {}
    for task in tasks:
        if task["difficulty"] == "Hard":
            subject = task["subject"]
            hard_counts[subject] = hard_counts.get(subject, 0) + 1
    return hard_counts



def analyze_pending_tasks(tasks):
    pending_counts = {}
    for task in tasks:
        if not task["completed"]:
            subject = task["subject"]
            pending_counts[subject] = pending_counts.get(subject, 0) + 1
    return pending_counts



def analyze_difficulty_workload(tasks):
    difficulty_time = {}
    for task in tasks:
        difficulty = task["difficulty"]
        difficulty_time[difficulty] = difficulty_time.get(difficulty, 0) + task["time"]
    return difficulty_time



def analyze_pending_time_by_subject(tasks):
    pending_time = {}
    for task in tasks:
        if not task["completed"]:
            subject = task["subject"]
            pending_time[subject] = pending_time.get(subject, 0) + task["time"]
    return pending_time



def display_summary(name, tasks, completed_tasks, pending_tasks, progress, total_time, remaining_time):
    print("\n========== STUDY SUMMARY ==========")
    print("Student:", name)
    print("Total Tasks:", len(tasks))
    print("Completed Tasks:", completed_tasks)
    print("Pending Tasks:", pending_tasks)
    print(f"Overall Progress: {progress:.2f}%")
    print("Total Study Time:", total_time, "minutes")
    print("Remaining Study Time:", remaining_time, "minutes")



def show_study_summary(student_name, tasks):
    """Display the detailed study analytics and personalized study plan."""

    overdue_tasks = sum(task["deadline_status"] == "Overdue" for task in tasks)
    due_today_tasks = sum(task["deadline_status"] == "Due Today" for task in tasks)
    upcoming_tasks = sum(task["deadline_status"] == "Upcoming" for task in tasks)
    overdue_percentage = (overdue_tasks / len(tasks) * 100) if tasks else 0

    print("\nDeadline Overview:")
    print("Overdue Tasks:", overdue_tasks)
    print("Tasks Due Today:", due_today_tasks)
    print("Upcoming Tasks:", upcoming_tasks)
    print(f"Overdue Task Percentage: {overdue_percentage:.2f}%")

    display_tasks(tasks)

    total_time = calculate_total_time(tasks)
    print(f"\nTotal Study Time: {total_time // 60} hours and {total_time % 60} minutes")


    completed_tasks = count_completed_tasks(tasks)
    pending_tasks = len(tasks) - completed_tasks
    progress = calculate_progress(tasks)
    remaining_time = calculate_remaining_time(tasks)
    completed_time = calculate_completed_time(tasks)

    print(f"\nOverall Progress: {progress:.2f}%")
    bar_length = 20
    filled_blocks = int(bar_length * progress / 100)
    progress_bar = "█" * filled_blocks + "░" * (bar_length - filled_blocks)
    print("\nStudy Progress:")
    print("[" + progress_bar + "]", f"{progress:.1f}%")
    print("\nRemaining Study Time:", remaining_time // 60, "hours and", remaining_time % 60, "minutes")
    print("\nCompleted Study Time:", completed_time // 60, "hours and", completed_time % 60, "minutes")

    time_completion_percentage = (completed_time / total_time * 100) if total_time else 0
    print(f"Study Time Completion: {time_completion_percentage:.2f}%")
    print("\n========== STUDY EFFICIENCY ==========")
    print("Total Planned Time:", total_time, "minutes")
    print("Completed Time:", completed_time, "minutes")
    print("Remaining Time:", remaining_time, "minutes")
    print(f"Time Completion: {time_completion_percentage:.2f}%")
    average_task_time = (total_time / len(tasks)) if tasks else 0
    print(f"\nAverage Time per Task: {average_task_time:.2f} minutes")

    # Task duration analysis
    if tasks:
        longest_task = max(tasks, key=lambda task: task["time"])
        shortest_task = min(tasks, key=lambda task: task["time"])
        print("\n========== LONGEST TASK ==========")
        print("Task:", longest_task["task"])
        print("Subject:", longest_task["subject"])
        print("Estimated Time:", longest_task["time"], "minutes")
        print("\n========== SHORTEST TASK ==========")
        print("Task:", shortest_task["task"])
        print("Subject:", shortest_task["subject"])
        print("Estimated Time:", shortest_task["time"], "minutes")

    pending_task_times = [task["time"] for task in tasks if not task["completed"]]
    average_pending_time = (sum(pending_task_times) / len(pending_task_times)) if pending_task_times else 0
    print(f"\nAverage Time per Pending Task: {average_pending_time:.2f} minutes")

    # Subject workload and progress
    subject_time = analyze_subject_workload(tasks)
    print("\nSubject-wise Study Workload:")
    for subject, minutes in subject_time.items():
        print(subject, ":", minutes // 60, "hours and", minutes % 60, "minutes")
    if subject_time:
        busiest_subject = max(subject_time, key=subject_time.get)
        print("\nSubject with the highest workload:", busiest_subject, "with", subject_time[busiest_subject], "minutes of study time.")

    subject_progress = analyze_subject_progress(tasks)
    print("\nSubject-wise Progress:")
    for subject, data in subject_progress.items():
        percent = (data["completed"] / data["total"] * 100) if data["total"] else 0
        print(subject, ":", data["completed"], "/", data["total"], "completed tasks (", f"{percent:.2f}%", ")")
    if subject_progress:
        best_subject = max(subject_progress, key=lambda subject: subject_progress[subject]["completed"] / subject_progress[subject]["total"])
        weakest_subject = min(subject_progress, key=lambda subject: subject_progress[subject]["completed"] / subject_progress[subject]["total"])
        best_percentage = subject_progress[best_subject]["completed"] / subject_progress[best_subject]["total"] * 100
        weakest_percentage = subject_progress[weakest_subject]["completed"] / subject_progress[weakest_subject]["total"] * 100
        print("\nSubject with the best progress:", best_subject, f"({best_percentage:.2f}%)")
        print("Subject Needing Most Attention:", weakest_subject, f"({weakest_percentage:.2f}%)")

    if tasks:
        completion_rate = completed_tasks / len(tasks) * 100
        pending_rate = pending_tasks / len(tasks) * 100
        print("\n========== TASK STATISTICS ==========")
        print(f"Completion Rate: {completion_rate:.2f}%")
        print(f"Pending Rate: {pending_rate:.2f}%")

    hard_subjects = analyze_difficult_subjects(tasks)
    if hard_subjects:
        difficult_subject = max(hard_subjects, key=hard_subjects.get)
        print("\nSubject with the most difficult tasks:", difficult_subject, "with", hard_subjects[difficult_subject], "hard tasks.")
    else:
        print("\nNo hard tasks were added.")

    pending_subjects = analyze_pending_tasks(tasks)
    print("\nPending Tasks by Subject:")
    for subject, count in pending_subjects.items():
        print(subject, ":", count, "pending tasks")

    difficulty_time = analyze_difficulty_workload(tasks)
    print("\nStudy Time by Difficulty:")
    for difficulty, minutes in difficulty_time.items():
        print(difficulty, ":", minutes // 60, "hours and", minutes % 60, "minutes")
    print("\n========== WORKLOAD DISTRIBUTION ==========")
    if total_time:
        for difficulty, minutes in difficulty_time.items():
            print(f"{difficulty}: {minutes / total_time * 100:.2f}% of total workload")
    else:
        print("No study workload available.")

    pending_time_by_subject = analyze_pending_time_by_subject(tasks)
    print("\n========== PENDING STUDY TIME BY SUBJECT ==========")
    for subject, minutes in pending_time_by_subject.items():
        print(subject, ":", minutes // 60, "hours and", minutes % 60, "minutes remaining")

    busiest_pending_subject = None

    if pending_time_by_subject:
        busiest_pending_subject = max(pending_time_by_subject, key=pending_time_by_subject.get)
        print("\nSubject with the Most Pending Study Time:", busiest_pending_subject)
        print("Remaining Time:", pending_time_by_subject[busiest_pending_subject], "minutes")

    if remaining_time:
        print("\n========== PENDING WORKLOAD DISTRIBUTION ==========")
        for subject, minutes in pending_time_by_subject.items():
            print(f"{subject}: {minutes / remaining_time * 100:.2f}% of remaining workload")
    else:
        print("\nAll study tasks are completed!")

    pending_tasks_list = [
        task for task in tasks
        if not task["completed"]    
    ]
    if tasks:
        longest_pending_task = max((task for task in tasks if not task["completed"]), key=lambda task: task["time"], default=None)
        if longest_pending_task:
            print("\n========== LONGEST PENDING TASK ==========")
            print("Task:", longest_pending_task["task"])
            print("Subject:", longest_pending_task["subject"])
            print("Time Required:", longest_pending_task["time"], "minutes")
            print("Deadline:", longest_pending_task["deadline"])

    for task in pending_tasks_list:
        priority_score = 0

        # Deadline priority
        if task["days_remaining"] < 0:
            priority_score += 100
        elif task["days_remaining"] == 0:
            priority_score += 80
        elif task["days_remaining"] <= 2:
            priority_score += 60
        elif task["days_remaining"] <= 5:
            priority_score += 40
        else:
            priority_score += 20

        # Difficulty priority
        if task["difficulty"] == "Hard":
            priority_score += 30
        elif task["difficulty"] == "Medium":
            priority_score += 20
        else:
            priority_score += 10

        task["priority_score"] = priority_score

    prioritized_tasks = sorted(
        pending_tasks_list,
        key=lambda task: task["priority_score"],
        reverse=True
    )

    print("\n========== SMART PRIORITY LIST ==========")

    for i, task in enumerate(prioritized_tasks, start=1):
        print(
            i, ".", task["task"],
            "| Subject:", task["subject"],
            "| Difficulty:", task["difficulty"],
            "| Days Left:", task["days_remaining"],
            "| Priority Score:", task["priority_score"]
        )



    print("\n========== STUDY RECOMMENDATIONS ==========")

    if not pending_tasks_list:
        print("Excellent! You have no pending study tasks.")

    else:
        overdue_tasks = [
            task for task in pending_tasks_list
            if task["days_remaining"] < 0
        ]

        hard_tasks = [
            task for task in pending_tasks_list
            if task["difficulty"] == "Hard"
        ]

        if overdue_tasks:
            print("Recommendation: Complete overdue tasks as soon as possible.")

        if hard_tasks:
            print("Recommendation: Give extra study time to difficult tasks.")

        if busiest_pending_subject:
            print("Recommendation: Focus more on", busiest_pending_subject,
                  "because it has the highest pending workload.")

        if remaining_time > 300:
            print("Recommendation: Divide your study sessions into smaller blocks.")

        elif remaining_time > 0:
            print("Recommendation: Make efficient use of your remaining study time.")

        else:
            print("Recommendation: Review your task estimates and plan your schedule.")



    print("\n========== YOUR PERSONALIZED STUDY PLAN ==========")

    if not prioritized_tasks:
        print("No pending tasks. Your study plan is clear!")

    else:
        for i, task in enumerate(prioritized_tasks, start=1):

            print(f"\nStudy Session {i}")
            print("-------------------------------------")
            print("Task:", task["task"])
            print("Subject:", task["subject"])
            print("Difficulty:", task["difficulty"])
            print("Estimated Time:", task["time"], "minutes")
            print("Deadline:", task["deadline"])
            print("Days Remaining:", task["days_remaining"])
            print("Priority Score:", task["priority_score"])

            if task["days_remaining"] < 0:
                print("Action: Complete immediately (overdue).")

            elif task["days_remaining"] == 0:
                print("Action: Complete today.")

            elif task["difficulty"] == "Hard":
                print("Action: Begin early and allocate focused time.")

            else:
                print("Action: Complete according to your schedule.")

    display_summary(student_name, tasks, completed_tasks, pending_tasks, progress, total_time, remaining_time)


# ==========================================
# Main program
# ==========================================

print("=====================================")
print("             StudyOS")
print("=====================================")
print("Your personalized study companion for effective learning.")

logged_in_user = profile_menu()

if logged_in_user is None:
    print("StudyOS closed.")
    raise SystemExit

student_name = logged_in_user["full_name"]

TASK_FILE = get_user_task_filename(logged_in_user)
migrate_legacy_tasks(logged_in_user)

print("Welcome to StudyOS,", student_name)

tasks = load_tasks()


while True:
    print("\n========== TASK MANAGEMENT ==========")
    print("1. View saved tasks")
    print("2. Add new tasks")
    print("3. Delete a task")
    print("4. Mark a task as completed")
    print("5. Continue to StudyOS")
    print("6. View Study Summary")

    choice = input("Enter your choice (1-6): ").strip()

    if choice == "1":
        if tasks:
            display_tasks(tasks)
        else:
            print("\nNo tasks available yet. Please add some tasks first.")

    elif choice == "2":
        new_tasks = create_tasks()

        if new_tasks:
            previous_task_count = len(tasks)
            tasks.extend(new_tasks)

            if save_tasks(tasks):
                print("New tasks added successfully!")
            else:
                del tasks[previous_task_count:]
                print("Tasks could not be saved. New tasks were not added.")
        else:
            print("No new tasks were added.")

    elif choice == "3":
        if not tasks:
            print("No tasks available to delete.")

        else:
            display_tasks(tasks)

            task_number = input(
                "Enter the task number you want to delete: "
            ).strip()

            if task_number.isdigit():
                task_index = int(task_number) - 1

                if 0 <= task_index < len(tasks):
                    confirmation = input(
                        f"Are you sure you want to delete "
                        f"'{tasks[task_index]['task']}'? (yes/no): "
                    ).strip().lower()

                    if confirmation == "yes":
                        deleted_task = tasks.pop(task_index)

                        if save_tasks(tasks):
                            print(
                                "Task deleted successfully:",
                                deleted_task["task"]
                            )
                        else:
                            tasks.insert(task_index, deleted_task)
                            print(
                                "Deletion cancelled because saving failed."
                            )

                    else:
                        print("Task deletion cancelled.")

                else:
                    print("Invalid task number.")

            else:
                print("Please enter a valid number.")

    elif choice == "4":
        if tasks:
            previous_statuses = [
                task["completed"] for task in tasks
            ]

            mark_completed_tasks(tasks)

            if not save_tasks(tasks):
                for task, previous_status in zip(
                    tasks, previous_statuses
                ):
                    task["completed"] = previous_status

                print(
                    "Changes were rolled back because saving failed."
                )
        else:
            print("No tasks available to mark as completed.")

    elif choice == "5":
        if not save_tasks(tasks):
            print(
                "Cannot switch profiles because current tasks "
                "could not be saved."
            )
            continue

        print("\nReturning to Profile Menu...")

        logged_in_user = profile_menu()

        if logged_in_user is None:
            print("StudyOS closed.")
            raise SystemExit

        student_name = logged_in_user["full_name"]
        TASK_FILE = get_user_task_filename(logged_in_user)

        migrate_legacy_tasks(logged_in_user)
        tasks = load_tasks()

        continue

    elif choice == "6":
        show_study_summary(student_name, tasks)

    else:
        print("Invalid choice. Please enter a number between 1 and 6.")
