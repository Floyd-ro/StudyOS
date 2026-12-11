const API_BASE_URL = "https://studyos-api-6jeo.onrender.com";

let tasks = [];
let editingTaskId = null;
let currentUser = null;
let studySettings = {
    theme: "light",
    browser_notifications: true
};

const elements = {
    greeting: document.getElementById("greeting"),
    accountName: document.getElementById("accountName"),
    profileAvatar: document.getElementById("profileAvatar"),
    logoutButton: document.getElementById("logoutButton"),

    totalTasks: document.getElementById("totalTasks"),
    completedTasks: document.getElementById("completedTasks"),
    pendingTasks: document.getElementById("pendingTasks"),
    progress: document.getElementById("progress"),

    totalStudyHours: document.getElementById("totalStudyHours"),
    completionRate: document.getElementById("completionRate"),
    completionDescription: document.getElementById("completionDescription"),
    completionProgressBar: document.getElementById("completionProgressBar"),

    subjectChart: document.getElementById("subjectChart"),
    difficultyChart: document.getElementById("difficultyChart"),

    analyticsCompleted: document.getElementById("analyticsCompleted"),
    analyticsPending: document.getElementById("analyticsPending"),

    completedBar: document.getElementById("completedBar"),
    pendingBar: document.getElementById("pendingBar"),

    productivityInsights: document.getElementById("productivityInsights"),

    taskList: document.getElementById("taskList"),
    taskMessage: document.getElementById("taskMessage"),
    taskSearch: document.getElementById("taskSearch"),
    taskFilter: document.getElementById("taskFilter"),

    taskModal: document.getElementById("taskModal"),
    modalTitle: document.getElementById("modalTitle"),
    taskForm: document.getElementById("taskForm"),
    taskName: document.getElementById("taskName"),
    taskSubject: document.getElementById("taskSubject"),
    taskDifficulty: document.getElementById("taskDifficulty"),
    estimatedTime: document.getElementById("estimatedTime"),
    taskDeadline: document.getElementById("taskDeadline"),
    saveTaskButton: document.getElementById("saveTaskButton"),

    overdueCount: document.getElementById("overdueCount"),
    dueTodayCount: document.getElementById("dueTodayCount"),
    upcomingCount: document.getElementById("upcomingCount"),
    upcomingDeadlines: document.getElementById("upcomingDeadlines"),
    priorityRecommendations: document.getElementById("priorityRecommendations"),

    settingsUsernameInput: document.getElementById("settingsUsernameInput"),
    saveUsernameButton: document.getElementById("saveUsernameButton"),
    usernameMessage: document.getElementById("usernameMessage"),
    settingsEmail: document.getElementById("settingsEmail"),
    settingsCreatedAt: document.getElementById("settingsCreatedAt"),
    themePreference: document.getElementById("themePreference"),
    notificationPreference: document.getElementById("notificationPreference"),
    saveSettingsButton: document.getElementById("saveSettingsButton"),
    settingsMessage: document.getElementById("settingsMessage")
};


// ==========================================
// API REQUEST HANDLER
// ==========================================

async function apiRequest(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            ...options,
            credentials: "include",
            headers: {
                "Content-Type": "application/json",
                ...options.headers
            }
        });

        const data = await response.json();

        return {
            success: response.ok,
            status: response.status,
            data
        };

    } catch (error) {
        console.error("StudyOS API Error:", error);

        return {
            success: false,
            status: 0,
            data: {
                message: "Unable to connect to the StudyOS server."
            }
        };
    }
}


// ==========================================
// MESSAGE HANDLING
// ==========================================

function showTaskMessage(message, type = "success") {
    elements.taskMessage.textContent = message;
    elements.taskMessage.className = `task-message ${type}`;
    elements.taskMessage.hidden = false;
}

function clearTaskMessage() {
    elements.taskMessage.textContent = "";
    elements.taskMessage.hidden = true;
}

const confirmationStyles = document.createElement("style");

confirmationStyles.textContent = `
    .studyos-confirm-overlay {
        position: fixed;
        inset: 0;
        z-index: 10000;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 20px;
        background: rgba(10, 10, 25, 0.6);
        backdrop-filter: blur(4px);
    }

    .studyos-confirm-modal {
        width: 100%;
        max-width: 420px;
        padding: 28px;
        border-radius: 16px;
        background: var(--card, #ffffff);
        color: var(--text, #24253b);
        box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
        animation: studyosModalAppear 0.2s ease;
    }

    .studyos-confirm-modal h2 {
        margin: 0 0 12px;
        font-size: 21px;
        color: var(--text, #24253b);
    }

    .studyos-confirm-message {
        margin: 0;
        line-height: 1.6;
        color: var(--muted, #85859a);
    }

    .studyos-confirm-actions {
        display: flex;
        justify-content: flex-end;
        gap: 12px;
        margin-top: 26px;
    }

    .studyos-confirm-actions button {
        padding: 10px 18px;
        border: none;
        border-radius: 8px;
        cursor: pointer;
        font: inherit;
        font-weight: 600;
    }

    .studyos-confirm-cancel {
        background: var(--background, #f1f1f7);
        color: var(--text, #24253b);
    }

    .studyos-confirm-submit {
        background: var(--primary, #7565e8);
        color: white;
    }

    .studyos-confirm-submit.danger {
        background: #dc4c4c;
        color: white;
    }

    .studyos-confirm-actions button:hover {
        opacity: 0.88;
    }

    @keyframes studyosModalAppear {
        from {
            opacity: 0;
            transform: translateY(10px) scale(0.98);
        }
        to {
            opacity: 1;
            transform: translateY(0) scale(1);
        }
    }
`;

document.head.appendChild(confirmationStyles);

// ==========================================
// CUSTOM CONFIRMATION MODAL
// ==========================================

function showConfirmationModal({
    title,
    message,
    confirmText = "Confirm",
    cancelText = "Cancel",
    danger = false
}) {
    return new Promise(resolve => {
        const overlay = document.createElement("div");
        overlay.className = "studyos-confirm-overlay";

        overlay.innerHTML = `
            <div class="studyos-confirm-modal"
                 role="dialog"
                 aria-modal="true"
                 aria-labelledby="confirmationTitle">

                <h2 id="confirmationTitle"></h2>
                <p class="studyos-confirm-message"></p>

                <div class="studyos-confirm-actions">
                    <button type="button"
                            class="studyos-confirm-cancel">
                        ${cancelText}
                    </button>

                    <button type="button"
                            class="studyos-confirm-submit">
                        ${confirmText}
                    </button>
                </div>
            </div>
        `;

        overlay.querySelector("h2").textContent = title;
        overlay.querySelector(".studyos-confirm-message").textContent = message;

        const cancelButton =
            overlay.querySelector(".studyos-confirm-cancel");

        const confirmButton =
            overlay.querySelector(".studyos-confirm-submit");

        if (danger) {
            confirmButton.classList.add("danger");
        }

        let finished = false;

        function finish(result) {
            if (finished) return;

            finished = true;
            document.removeEventListener("keydown", handleKeydown);
            overlay.remove();

            resolve(result);
        }

        function handleKeydown(event) {
            if (event.key === "Escape") {
                finish(false);
            }
        }

        cancelButton.addEventListener("click", () => finish(false));
        confirmButton.addEventListener("click", () => finish(true));

        overlay.addEventListener("click", event => {
            if (event.target === overlay) {
                finish(false);
            }
        });

        document.addEventListener("keydown", handleKeydown);

        document.body.appendChild(overlay);
        cancelButton.focus();
    });
}

function showSettingsMessage(message, type = "success") {
    elements.settingsMessage.textContent = message;
    elements.settingsMessage.className = `settings-message ${type}`;
}

function showUsernameMessage(message, type = "success") {
    elements.usernameMessage.textContent = message;
    elements.usernameMessage.className = `settings-message ${type}`;
}

function updateUsernameDisplay(username) {
    elements.accountName.textContent = `Logged in as ${username}`;

    elements.profileAvatar.textContent =
        username.charAt(0).toUpperCase();

    const hour = new Date().getHours();

    let greeting = "Good evening";

    if (hour < 12) {
        greeting = "Good morning";
    } else if (hour < 18) {
        greeting = "Good afternoon";
    }

    elements.greeting.textContent = `${greeting}, ${username}!`;
}


// ==========================================
// AUTHENTICATION
// ==========================================

async function loadUser() {
    const result = await apiRequest("/api/me");

    if (!result.success) {
        window.location.href = "login.html";
        return false;
    }

    const user = result.data.user;
    currentUser = user;

    updateUsernameDisplay(user.username);

    elements.settingsUsernameInput.value = user.username;
    elements.settingsEmail.textContent = user.email || "Not available";
    elements.settingsCreatedAt.textContent =
        formatAccountDate(user.created_at);

    return true;
}


async function saveUsername() {
    const username = elements.settingsUsernameInput.value.trim();

    if (username.length < 3 || username.length > 50) {
        showUsernameMessage(
            "Username must contain 3–50 characters.",
            "error"
        );
        return;
    }

    if (currentUser && username === currentUser.username) {
        showUsernameMessage("This is already your username.", "error");
        return;
    }

    elements.saveUsernameButton.disabled = true;
    elements.saveUsernameButton.textContent = "Updating...";

    const result = await apiRequest("/api/profile/username", {
        method: "PUT",
        body: JSON.stringify({ username })
    });

    elements.saveUsernameButton.disabled = false;
    elements.saveUsernameButton.textContent = "Update";

    if (!result.success) {
        showUsernameMessage(
            result.data.message || "Could not update your username.",
            "error"
        );
        return;
    }

    const savedUsername = result.data.username || username;

    currentUser.username = savedUsername;
    elements.settingsUsernameInput.value = savedUsername;

    updateUsernameDisplay(savedUsername);

    showUsernameMessage(
        result.data.message || "Username updated successfully."
    );
}


function formatAccountDate(dateValue) {
    if (!dateValue) {
        return "Not available";
    }

    const date = new Date(dateValue);

    if (Number.isNaN(date.getTime())) {
        return String(dateValue);
    }

    return date.toLocaleDateString(undefined, {
        year: "numeric",
        month: "long",
        day: "numeric"
    });
}


async function logout() {
    const confirmed = await showConfirmationModal({
        title: "Log out?",
        message: "Are you sure you want to log out of StudyOS?",
        confirmText: "Log Out",
        cancelText: "Cancel"
    });

    if (!confirmed) return;

    const result = await apiRequest("/api/logout", {
        method: "POST"
    });

    if (result.success) {
        window.location.href = "login.html";
        return;
    }

    showTaskMessage(
        result.data.message || "Unable to log out.",
        "error"
    );
}


// ==========================================
// SETTINGS & PERSONALIZATION
// ==========================================

function applyTheme(theme) {
    const selectedTheme =
        theme === "dark" ? "dark" : "light";

    document.documentElement.setAttribute(
        "data-theme",
        selectedTheme
    );

    studySettings.theme = selectedTheme;
}


async function loadSettings() {
    const result = await apiRequest("/api/settings");

    if (!result.success) {
        showSettingsMessage(
            result.data.message || "Could not load your settings.",
            "error"
        );

        return false;
    }

    const savedSettings = result.data.settings || {};

    studySettings = {
        theme: savedSettings.theme === "dark" ? "dark" : "light",
        browser_notifications:
            savedSettings.browser_notifications !== false
    };

    elements.themePreference.value = studySettings.theme;

    elements.notificationPreference.checked =
        studySettings.browser_notifications;

    applyTheme(studySettings.theme);

    try {
        localStorage.setItem(
            "studyos_notifications_enabled",
            String(studySettings.browser_notifications)
        );
    } catch (error) {
        console.warn("Could not synchronize notification preference:", error);
    }

    return true;
}


async function saveSettings() {
    const updatedSettings = {
        theme: elements.themePreference.value,
        browser_notifications:
            elements.notificationPreference.checked
    };

    if (!["light", "dark"].includes(updatedSettings.theme)) {
        showSettingsMessage("Please select a valid theme.", "error");
        return;
    }

    elements.saveSettingsButton.disabled = true;
    elements.saveSettingsButton.textContent = "Saving...";

    const result = await apiRequest("/api/settings", {
        method: "PUT",
        body: JSON.stringify(updatedSettings)
    });

    elements.saveSettingsButton.disabled = false;
    elements.saveSettingsButton.textContent = "Save Settings";

    if (!result.success) {
        showSettingsMessage(
            result.data.message || "Could not save your settings.",
            "error"
        );

        return;
    }

    const savedSettings = result.data.settings || updatedSettings;

    studySettings = {
        theme: savedSettings.theme === "dark" ? "dark" : "light",
        browser_notifications:
            savedSettings.browser_notifications !== false
    };

    applyTheme(studySettings.theme);

    try {
        localStorage.setItem(
            "studyos_notifications_enabled",
            String(studySettings.browser_notifications)
        );
    } catch (error) {
        console.warn("Could not synchronize notification preference:", error);
    }

    elements.themePreference.value = studySettings.theme;

    elements.notificationPreference.checked =
        studySettings.browser_notifications;

    showSettingsMessage("Your settings have been saved successfully!");
}


function previewTheme() {
    applyTheme(elements.themePreference.value);
}


function restoreSavedTheme() {
    elements.themePreference.value = studySettings.theme;
    applyTheme(studySettings.theme);
}


// ==========================================
// DASHBOARD STATISTICS
// ==========================================

async function loadDashboard() {
    const result = await apiRequest("/api/dashboard");

    if (!result.success) {
        showTaskMessage(
            "Could not load dashboard statistics.",
            "error"
        );

        return;
    }

    const data = result.data;
    const stats = data.statistics;

    elements.totalTasks.textContent = stats.total_tasks;
    elements.completedTasks.textContent = stats.completed_tasks;
    elements.pendingTasks.textContent = stats.pending_tasks;
    elements.progress.textContent = `${stats.progress}%`;

    renderAnalytics(data);
}


// ==========================================
// ANALYTICS
// ==========================================

function renderAnalytics(data) {
    const stats = data.statistics;
    const completion = data.completion;

    renderStudyTime(stats.total_minutes);

    renderCompletion(
        stats.progress,
        completion.completed,
        completion.pending,
        stats.total_tasks
    );

    renderSubjectDistribution(data.subject_distribution);
    renderDifficultyDistribution(data.difficulty_distribution);
    renderProductivityInsights(data);
}


function renderStudyTime(totalMinutes) {
    const hours = Math.floor(totalMinutes / 60);
    const minutes = totalMinutes % 60;

    elements.totalStudyHours.textContent =
        `${hours}h ${minutes}m`;
}


function renderCompletion(progress, completed, pending, total) {
    elements.completionRate.textContent = `${progress}%`;

    elements.completionProgressBar.style.width =
        `${progress}%`;

    elements.analyticsCompleted.textContent = completed;
    elements.analyticsPending.textContent = pending;

    elements.completionDescription.textContent =
        total === 0
            ? "Add tasks to begin tracking your progress."
            : `${completed} out of ${total} tasks completed.`;

    const completedPercentage =
        total > 0 ? (completed / total) * 100 : 0;

    const pendingPercentage =
        total > 0 ? (pending / total) * 100 : 100;

    elements.completedBar.style.width =
        `${completedPercentage}%`;

    elements.pendingBar.style.width =
        `${pendingPercentage}%`;
}


function renderSubjectDistribution(subjects) {
    elements.subjectChart.replaceChildren();

    if (!subjects || subjects.length === 0) {
        elements.subjectChart.appendChild(
            createEmptyMessage("No subject data available yet.")
        );

        return;
    }

    const maximum = Math.max(
        ...subjects.map(subject => subject.total_tasks)
    );

    subjects.forEach(subject => {
        const percentage =
            maximum > 0
                ? (subject.total_tasks / maximum) * 100
                : 0;

        const item = document.createElement("div");
        item.className = "distribution-item";

        const heading = document.createElement("div");
        heading.className = "distribution-heading";

        const name = document.createElement("span");
        name.textContent = subject.subject;

        const count = document.createElement("strong");
        count.textContent =
            `${subject.total_tasks} task${subject.total_tasks === 1 ? "" : "s"}`;

        heading.append(name, count);

        const track = document.createElement("div");
        track.className = "distribution-track";

        const fill = document.createElement("div");
        fill.className = "distribution-fill subject-fill";
        fill.style.width = `${percentage}%`;

        track.appendChild(fill);

        const detail = document.createElement("p");
        detail.className = "distribution-detail";

        detail.textContent =
            `${subject.completed_tasks} completed · ${subject.pending_tasks} pending`;

        item.append(heading, track, detail);

        elements.subjectChart.appendChild(item);
    });
}


function renderDifficultyDistribution(difficulties) {
    elements.difficultyChart.replaceChildren();

    const levels = [
        { name: "Easy", className: "easy-fill" },
        { name: "Medium", className: "medium-fill" },
        { name: "Hard", className: "hard-fill" }
    ];

    const maximum = Math.max(
        1,
        ...Object.values(difficulties)
    );

    levels.forEach(level => {
        const count = difficulties[level.name] || 0;
        const percentage = (count / maximum) * 100;

        const item = document.createElement("div");
        item.className = "distribution-item";

        const heading = document.createElement("div");
        heading.className = "distribution-heading";

        const name = document.createElement("span");
        name.textContent = level.name;

        const number = document.createElement("strong");
        number.textContent =
            `${count} task${count === 1 ? "" : "s"}`;

        heading.append(name, number);

        const track = document.createElement("div");
        track.className = "distribution-track";

        const fill = document.createElement("div");
        fill.className =
            `distribution-fill ${level.className}`;

        fill.style.width = `${percentage}%`;

        track.appendChild(fill);
        item.append(heading, track);

        elements.difficultyChart.appendChild(item);
    });
}


function renderProductivityInsights(data) {
    elements.productivityInsights.replaceChildren();

    const stats = data.statistics;
    const subjects = data.subject_distribution;
    const difficulties = data.difficulty_distribution;

    const insights = [];

    if (stats.total_tasks === 0) {
        insights.push({
            title: "Start your study journey",
            description:
                "Add your first task to begin tracking your study activity."
        });

    } else {
        if (stats.progress === 100) {
            insights.push({
                title: "All tasks completed",
                description:
                    "You've completed every task currently in your study list."
            });

        } else if (stats.progress >= 70) {
            insights.push({
                title: "Strong progress",
                description:
                    "You've completed most of your current tasks. Keep up the steady work."
            });

        } else if (stats.progress > 0) {
            insights.push({
                title: "Progress underway",
                description:
                    "You've started completing your tasks. Keep working through your remaining workload."
            });

        } else {
            insights.push({
                title: "Ready to get started",
                description:
                    "Your tasks are waiting. Complete one to begin building your progress."
            });
        }

        const hardestSubject = subjects.length
            ? subjects.reduce((previous, current) =>
                current.total_tasks > previous.total_tasks
                    ? current
                    : previous
            )
            : null;

        if (hardestSubject) {
            insights.push({
                title: "Largest subject workload",
                description:
                    `${hardestSubject.subject} currently has ${hardestSubject.total_tasks} tasks in your study list.`
            });
        }

        if (difficulties.Hard > 0) {
            insights.push({
                title: "Challenging tasks",
                description:
                    `You have ${difficulties.Hard} hard task${difficulties.Hard === 1 ? "" : "s"} to work through.`
            });
        }

        if (stats.pending_tasks > 0) {
            insights.push({
                title: "Remaining workload",
                description:
                    `${stats.pending_tasks} task${stats.pending_tasks === 1 ? "" : "s"} still need${stats.pending_tasks === 1 ? "s" : ""} attention.`
            });
        }
    }

    insights.forEach(insight => {
        const item = document.createElement("div");
        item.className = "insight-item";

        const marker = document.createElement("span");
        marker.className = "insight-marker";
        marker.textContent = "✦";

        const content = document.createElement("div");

        const title = document.createElement("h4");
        title.textContent = insight.title;

        const description = document.createElement("p");
        description.textContent = insight.description;

        content.append(title, description);
        item.append(marker, content);

        elements.productivityInsights.appendChild(item);
    });
}

function createEmptyMessage(message) {
    const paragraph = document.createElement("p");

    paragraph.className = "empty-state";
    paragraph.textContent = message;

    return paragraph;
}


// ==========================================
// TASK LOADING
// ==========================================

async function loadTasks() {
    const result = await apiRequest("/api/tasks");

    if (!result.success) {
        showTaskMessage(
            result.data.message || "Could not load your tasks.",
            "error"
        );

        return false;
    }

    tasks = result.data.tasks || [];

    renderTasks();
    renderDeadlineManagement();

    return true;
}


// ==========================================
// TASK DISPLAY
// ==========================================

function renderTasks() {
    const searchTerm = elements.taskSearch.value
        .trim()
        .toLowerCase();

    const filter = elements.taskFilter.value;

    const filteredTasks = tasks.filter(task => {
        const matchesSearch =
            task.task_name.toLowerCase().includes(searchTerm) ||
            task.subject.toLowerCase().includes(searchTerm);

        const isCompleted =
            task.completed === true ||
            task.completed === 1;

        const matchesFilter =
            filter === "all" ||
            (filter === "completed" && isCompleted) ||
            (filter === "pending" && !isCompleted);

        return matchesSearch && matchesFilter;
    });

    elements.taskList.replaceChildren();

    if (filteredTasks.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.className = "empty-state";

        emptyMessage.textContent = tasks.length === 0
            ? "No tasks yet. Add your first study task!"
            : "No tasks match your search or filter.";

        elements.taskList.appendChild(emptyMessage);
        return;
    }

    filteredTasks.forEach(task => {
        elements.taskList.appendChild(createTaskElement(task));
    });
}


function createTaskElement(task) {
    const isCompleted =
        task.completed === true ||
        task.completed === 1;

    const taskElement = document.createElement("article");
    taskElement.className = "task-item";

    if (isCompleted) {
        taskElement.classList.add("task-completed");
    }

    const details = document.createElement("div");
    details.className = "task-details";

    const title = document.createElement("h3");
    title.textContent = task.task_name;

    const information = document.createElement("p");
    information.textContent =
        `${task.subject} • ${task.difficulty} • ${task.estimated_time} minutes`;

    const deadline = document.createElement("p");
    deadline.className = "task-deadline";
    deadline.textContent = task.deadline
        ? `Deadline: ${formatDate(task.deadline)}`
        : "No deadline set";

    const status = document.createElement("span");
    status.className = "task-status";
    status.textContent = isCompleted ? "Completed" : "Pending";

    details.append(title, information, deadline, status);

    if (task.deadline && !isCompleted) {
        const deadlineInfo = getDeadlineInfo(task.deadline);
        const deadlineBadge = document.createElement("span");

        deadlineBadge.className =
            `deadline-badge ${deadlineInfo.className}`;

        deadlineBadge.textContent = deadlineInfo.label;
        details.appendChild(deadlineBadge);
    }

    if (!isCompleted) {
        const priority = getTaskPriority(task);
        const priorityBadge = document.createElement("span");

        priorityBadge.className =
            `priority-badge priority-${priority.level.toLowerCase()}`;

        priorityBadge.textContent = `${priority.level} priority`;
        details.appendChild(priorityBadge);
    }

    const actions = document.createElement("div");
    actions.className = "task-actions";

    const completeButton = document.createElement("button");
    completeButton.textContent = isCompleted ? "Undo" : "Complete";
    completeButton.className = "complete-button";

    completeButton.addEventListener("click", () => {
        toggleTaskCompletion(task.task_id);
    });

    const editButton = document.createElement("button");
    editButton.textContent = "Edit";
    editButton.className = "edit-button";

    editButton.addEventListener("click", () => {
        openEditModal(task);
    });

    const deleteButton = document.createElement("button");
    deleteButton.textContent = "Delete";
    deleteButton.className = "delete-button";

    deleteButton.addEventListener("click", () => {
        deleteTask(task.task_id);
    });

    actions.append(completeButton, editButton, deleteButton);
    taskElement.append(details, actions);

    return taskElement;
}


function formatDate(dateValue) {
    if (!dateValue) {
        return "";
    }

    const date = new Date(`${dateValue}T00:00:00`);

    if (Number.isNaN(date.getTime())) {
        return dateValue;
    }

    return date.toLocaleDateString();
}


// ==========================================
// DEADLINE MANAGEMENT & SMART PRIORITIES
// ==========================================

function getLocalDateKey(date = new Date()) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;
}


function getDaysUntilDeadline(deadline) {
    if (!deadline) {
        return null;
    }

    const [year, month, day] = deadline.split("-").map(Number);
    const deadlineUTC = Date.UTC(year, month - 1, day);

    const todayKey = getLocalDateKey();
    const [todayYear, todayMonth, todayDay] =
        todayKey.split("-").map(Number);

    const todayUTC = Date.UTC(
        todayYear,
        todayMonth - 1,
        todayDay
    );

    return Math.round((deadlineUTC - todayUTC) / 86400000);
}


function getDeadlineInfo(deadline) {
    const days = getDaysUntilDeadline(deadline);

    if (days === null) {
        return {
            label: "No deadline",
            className: "deadline-none"
        };
    }

    if (days < 0) {
        return {
            label: `${Math.abs(days)} day${Math.abs(days) === 1 ? "" : "s"} overdue`,
            className: "deadline-overdue"
        };
    }

    if (days === 0) {
        return {
            label: "Due today",
            className: "deadline-today"
        };
    }

    if (days === 1) {
        return {
            label: "Due tomorrow",
            className: "deadline-soon"
        };
    }

    return {
        label: `Due in ${days} days`,
        className: days <= 7 ? "deadline-soon" : "deadline-upcoming"
    };
}


function getTaskPriority(task) {
    const days = getDaysUntilDeadline(task.deadline);
    let score = 0;

    if (days !== null) {
        if (days < 0) {
            score += 110 + Math.min(Math.abs(days), 30);
        } else if (days === 0) {
            score += 100;
        } else if (days <= 3) {
            score += 85;
        } else if (days <= 7) {
            score += 55 - days;
        } else if (days <= 14) {
            score += 25;
        }
    }

    if (task.difficulty === "Hard") {
        score += 15;
    } else if (task.difficulty === "Medium") {
        score += 8;
    }

    let level = "Low";

    if (days !== null && days <= 0) {
        level = "Urgent";
    } else if (days !== null && days <= 3) {
        level = "High";
    } else if (score >= 55) {
        level = "High";
    } else if (score >= 25) {
        level = "Medium";
    }

    return { score, level, days };
}


function createDeadlineItem(task) {
    const item = document.createElement("div");
    item.className = "deadline-item";

    const content = document.createElement("div");
    content.className = "deadline-item-content";

    const title = document.createElement("h4");
    title.textContent = task.task_name;

    const detail = document.createElement("p");
    detail.textContent =
        `${task.subject} · ${formatDate(task.deadline)}`;

    const status = document.createElement("span");
    const info = getDeadlineInfo(task.deadline);

    status.className = `deadline-badge ${info.className}`;
    status.textContent = info.label;

    content.append(title, detail, status);
    item.appendChild(content);

    return item;
}


function createPriorityItem(task) {
    const item = document.createElement("div");
    item.className = "priority-item";

    const content = document.createElement("div");
    content.className = "priority-item-content";

    const title = document.createElement("h4");
    title.textContent = task.task_name;

    const detail = document.createElement("p");
    detail.textContent = `${task.subject} · ${task.difficulty}`;

    const priority = getTaskPriority(task);
    const badge = document.createElement("span");

    badge.className =
        `priority-badge priority-${priority.level.toLowerCase()}`;

    badge.textContent = `${priority.level} priority`;

    content.append(title, detail, badge);
    item.appendChild(content);

    return item;
}

function renderDeadlineManagement() {
    const pendingTasks = tasks.filter(task =>
        task.completed !== true && task.completed !== 1
    );

    const overdueTasks = pendingTasks.filter(task =>
        task.deadline && getDaysUntilDeadline(task.deadline) < 0
    );

    const dueTodayTasks = pendingTasks.filter(task =>
        task.deadline && getDaysUntilDeadline(task.deadline) === 0
    );

    const dueWithinSevenDays = pendingTasks.filter(task => {
        if (!task.deadline) {
            return false;
        }

        const days = getDaysUntilDeadline(task.deadline);
        return days >= 1 && days <= 7;
    });

    elements.overdueCount.textContent = overdueTasks.length;
    elements.dueTodayCount.textContent = dueTodayTasks.length;
    elements.upcomingCount.textContent = dueWithinSevenDays.length;

    const upcoming = pendingTasks
        .filter(task => task.deadline)
        .sort((a, b) => a.deadline.localeCompare(b.deadline))
        .slice(0, 6);

    elements.upcomingDeadlines.replaceChildren();

    if (upcoming.length === 0) {
        elements.upcomingDeadlines.appendChild(
            createEmptyMessage(
                "No upcoming deadlines. Add a deadline to a task to see it here."
            )
        );
    } else {
        upcoming.forEach(task => {
            elements.upcomingDeadlines.appendChild(
                createDeadlineItem(task)
            );
        });
    }

    const recommendations = [...pendingTasks]
        .sort((a, b) =>
            getTaskPriority(b).score - getTaskPriority(a).score
        )
        .slice(0, 4);

    elements.priorityRecommendations.replaceChildren();

    if (recommendations.length === 0) {
        elements.priorityRecommendations.appendChild(
            createEmptyMessage(
                "You're all caught up! Add a task when you're ready."
            )
        );
    } else {
        recommendations.forEach(task => {
            elements.priorityRecommendations.appendChild(
                createPriorityItem(task)
            );
        });
    }
}


// ==========================================
// MODAL MANAGEMENT
// ==========================================

function openAddModal() {
    editingTaskId = null;

    elements.taskForm.reset();
    elements.taskDifficulty.value = "Medium";
    elements.estimatedTime.value = 30;

    elements.modalTitle.textContent = "Add a study task";
    elements.saveTaskButton.textContent = "Save Task";

    elements.taskModal.hidden = false;
    elements.taskName.focus();
}


function openEditModal(task) {
    editingTaskId = task.task_id;

    elements.taskName.value = task.task_name;
    elements.taskSubject.value = task.subject;
    elements.taskDifficulty.value = task.difficulty;
    elements.estimatedTime.value = task.estimated_time;
    elements.taskDeadline.value = task.deadline || "";

    elements.modalTitle.textContent = "Edit study task";
    elements.saveTaskButton.textContent = "Update Task";

    elements.taskModal.hidden = false;
    elements.taskName.focus();
}


function closeModal() {
    elements.taskModal.hidden = true;
    elements.taskForm.reset();
    editingTaskId = null;
}


// ==========================================
// CREATE AND UPDATE TASKS
// ==========================================

async function saveTask(event) {
    event.preventDefault();

    const taskData = {
        task_name: elements.taskName.value.trim(),
        subject: elements.taskSubject.value,
        difficulty: elements.taskDifficulty.value,
        estimated_time: Number(elements.estimatedTime.value),
        deadline: elements.taskDeadline.value || null
    };

    if (!taskData.task_name) {
        showTaskMessage("Please enter a task name.", "error");
        return;
    }

    if (!Number.isInteger(taskData.estimated_time) ||
        taskData.estimated_time < 1 ||
        taskData.estimated_time > 10080) {

        showTaskMessage("Enter a valid study time.", "error");
        return;
    }

    elements.saveTaskButton.disabled = true;
    elements.saveTaskButton.textContent = "Saving...";

    const isEditing = editingTaskId !== null;

    const endpoint = isEditing
        ? `/api/tasks/${editingTaskId}`
        : "/api/tasks";

    const result = await apiRequest(endpoint, {
        method: isEditing ? "PUT" : "POST",
        body: JSON.stringify(taskData)
    });

    elements.saveTaskButton.disabled = false;

    elements.saveTaskButton.textContent =
        isEditing ? "Update Task" : "Save Task";

    if (!result.success) {
        showTaskMessage(
            result.data.message || "Could not save the task.",
            "error"
        );

        return;
    }

    closeModal();
    await refreshStudyOS();

    showTaskMessage(
        isEditing
            ? "Task updated successfully!"
            : "Task created successfully!"
    );
}


// ==========================================
// COMPLETE OR UNDO TASKS
// ==========================================

async function toggleTaskCompletion(taskId) {
    const task = tasks.find(
        item => item.task_id === taskId
    );

    if (!task) {
        showTaskMessage("Task not found.", "error");
        return;
    }

    const isCompleted =
        task.completed === true ||
        task.completed === 1;

    const result = await apiRequest(
        `/api/tasks/${taskId}/complete`,
        {
            method: "PATCH",
            body: JSON.stringify({
                completed: !isCompleted
            })
        }
    );

    if (!result.success) {
        showTaskMessage(
            result.data.message || "Could not update task status.",
            "error"
        );

        return;
    }

    await refreshStudyOS();

    showTaskMessage(
        isCompleted
            ? "Task marked as pending!"
            : "Task completed successfully!"
    );
}


// ==========================================
// DELETE TASKS
// ==========================================
async function deleteTask(taskId) {
    const confirmed = await showConfirmationModal({
        title: "Delete Task?",
        message: "Are you sure you want to delete this task? This action cannot be undone.",
        confirmText: "Delete Task",
        cancelText: "Keep Task",
        danger: true
    });

    if (!confirmed) return;

    const result = await apiRequest(
        `/api/tasks/${taskId}`,
        {
            method: "DELETE"
        }
    );

    if (!result.success) {
        showTaskMessage(
            result.data.message || "Could not delete the task.",
            "error"
        );

        return;
    }

    await refreshStudyOS();
    showTaskMessage("Task deleted successfully!");
}


// ==========================================
// REFRESH EVERYTHING
// ==========================================

async function refreshStudyOS() {
    clearTaskMessage();

    await Promise.all([
        loadTasks(),
        loadDashboard()
    ]);
}

// ==========================================
// EVENT LISTENERS
// ==========================================

// Task controls

document.getElementById("addTaskButton")
    .addEventListener("click", openAddModal);

document.getElementById("closeModalButton")
    .addEventListener("click", closeModal);

document.getElementById("cancelTaskButton")
    .addEventListener("click", closeModal);

elements.taskModal.addEventListener("click", event => {
    if (event.target === elements.taskModal) {
        closeModal();
    }
});

document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !elements.taskModal.hidden) {
        closeModal();
    }
});

elements.taskForm.addEventListener("submit", saveTask);
elements.taskSearch.addEventListener("input", renderTasks);
elements.taskFilter.addEventListener("change", renderTasks);
elements.logoutButton.addEventListener("click", logout);


// Settings controls

elements.themePreference.addEventListener("change", previewTheme);

elements.saveSettingsButton.addEventListener("click", saveSettings);

elements.saveUsernameButton.addEventListener("click", saveUsername);

elements.settingsUsernameInput.addEventListener("input", () => {
    elements.usernameMessage.textContent = "";
    elements.usernameMessage.className = "settings-message";
});

elements.settingsUsernameInput.addEventListener("keydown", event => {
    if (event.key === "Enter") {
        event.preventDefault();
        saveUsername();
    }
});

elements.themePreference.addEventListener("blur", () => {
    // No automatic restoration here: the user may still be
    // editing other settings before saving.
});


// ==========================================
// SIDEBAR NAVIGATION
// ==========================================

const sidebarLinks = document.querySelectorAll(".sidebar nav a");

sidebarLinks.forEach(link => {
    link.addEventListener("click", () => {

        // Remove active state from every sidebar link.
        sidebarLinks.forEach(item => {
            item.classList.remove("active");
            item.removeAttribute("aria-current");
        });

        // Highlight the selected link.
        link.classList.add("active");
        link.setAttribute("aria-current", "page");

    });
});


// ==========================================
// INITIALIZE STUDYOS
// ==========================================

async function initializeDashboard() {
    const authenticated = await loadUser();

    if (!authenticated) {
        return;
    }

    await loadSettings();

    await refreshStudyOS();
}

document.addEventListener(
    "DOMContentLoaded",
    initializeDashboard
);