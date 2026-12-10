// ==========================================
// STUDYOS - STUDY REMINDERS & NOTIFICATIONS
// ==========================================

const REMINDER_API = "http://127.0.0.1:5000";
const REMINDER_ENABLED_KEY = "studyos_notifications_enabled";
const REMINDER_HISTORY_KEY = "studyos_notification_history";

let reminderTasks = [];
let reminderCheckInterval = null;


// ==========================================
// DATE HELPERS
// ==========================================

function getReminderDateKey(date = new Date()) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;
}


function getDaysUntilDeadline(deadline) {
    if (!deadline) {
        return null;
    }

    const today = getReminderDateKey();
    const todayDate = new Date(`${today}T00:00:00`);
    const deadlineDate = new Date(`${deadline}T00:00:00`);

    if (Number.isNaN(deadlineDate.getTime())) {
        return null;
    }

    return Math.round(
        (deadlineDate - todayDate) / (1000 * 60 * 60 * 24)
    );
}


function formatReminderDate(deadline) {
    if (!deadline) {
        return "No deadline";
    }

    return new Date(`${deadline}T00:00:00`)
        .toLocaleDateString(undefined, {
            day: "numeric",
            month: "short",
            year: "numeric"
        });
}


function isReminderTaskCompleted(task) {
    return task.completed === true || task.completed === 1;
}


// ==========================================
// NOTIFICATION HISTORY
// ==========================================

function getReminderHistory() {
    try {
        return JSON.parse(
            localStorage.getItem(REMINDER_HISTORY_KEY) || "{}"
        );
    } catch {
        return {};
    }
}


function saveReminderHistory(history) {
    localStorage.setItem(
        REMINDER_HISTORY_KEY,
        JSON.stringify(history)
    );
}


function hasReminderBeenSent(key) {
    const history = getReminderHistory();
    return Boolean(history[key]);
}


function markReminderAsSent(key) {
    const history = getReminderHistory();

    history[key] = true;

    // Keep the history from growing indefinitely.
    const entries = Object.keys(history);

    if (entries.length > 100) {
        entries.slice(0, entries.length - 100).forEach(oldKey => {
            delete history[oldKey];
        });
    }

    saveReminderHistory(history);
}


// ==========================================
// REMINDER CLASSIFICATION
// ==========================================

function getReminderCategory(task) {
    if (isReminderTaskCompleted(task) || !task.deadline) {
        return null;
    }

    const days = getDaysUntilDeadline(task.deadline);

    if (days === null) {
        return null;
    }

    if (days < 0) {
        return "overdue";
    }

    if (days === 0) {
        return "today";
    }

    if (days === 1) {
        return "tomorrow";
    }

    return null;
}


function getReminderMessage(category) {
    const messages = {
        overdue: "You have overdue study tasks.",
        today: "Some study tasks are due today.",
        tomorrow: "You have study tasks due tomorrow."
    };

    return messages[category] || "You have study reminders.";
}


// ==========================================
// BROWSER NOTIFICATIONS
// ==========================================

function notificationsAreEnabled() {
    return (
        localStorage.getItem(REMINDER_ENABLED_KEY) === "true" &&
        "Notification" in window &&
        Notification.permission === "granted"
    );
}


function sendReminderNotification(category, matchingTasks) {
    if (!notificationsAreEnabled() || matchingTasks.length === 0) {
        return;
    }

    const today = getReminderDateKey();
    const historyKey = `${category}_${today}`;

    if (hasReminderBeenSent(historyKey)) {
        return;
    }

    const taskNames = matchingTasks
        .slice(0, 3)
        .map(task => task.task_name);

    let body = taskNames.join(", ");

    if (matchingTasks.length > 3) {
        body += ` and ${matchingTasks.length - 3} more`;
    }

    const notification = new Notification(
        "StudyOS Study Reminder",
        {
            body: `${getReminderMessage(category)} ${body}`,
            tag: `studyos-${category}-${today}`,
            icon: "https://cdn-icons-png.flaticon.com/512/3135/3135755.png"
        }
    );

    notification.onclick = () => {
        window.focus();
        notification.close();

        document.getElementById("reminderPanel")
            ?.scrollIntoView({ behavior: "smooth" });
    };

    markReminderAsSent(historyKey);
}


function checkBrowserNotifications() {
    if (!notificationsAreEnabled()) {
        return;
    }

    const categories = ["overdue", "today", "tomorrow"];

    categories.forEach(category => {
        const matchingTasks = reminderTasks.filter(
            task => getReminderCategory(task) === category
        );

        sendReminderNotification(category, matchingTasks);
    });
}


// ==========================================
// REMINDER PANEL
// ==========================================

function createReminderElement(task) {
    const category = getReminderCategory(task);

    const item = document.createElement("article");
    item.className = `reminder-item reminder-${category}`;

    const details = document.createElement("div");
    details.className = "reminder-details";

    const title = document.createElement("h4");
    title.textContent = task.task_name;

    const subject = document.createElement("p");
    subject.textContent = `${task.subject} · ${task.difficulty}`;

    const deadline = document.createElement("p");
    deadline.textContent = `Deadline: ${formatReminderDate(task.deadline)}`;

    details.append(title, subject, deadline);

    const status = document.createElement("span");
    status.className = "reminder-status";

    const labels = {
        overdue: "Overdue",
        today: "Due today",
        tomorrow: "Due tomorrow"
    };

    status.textContent = labels[category];

    item.append(details, status);

    return item;
}


function renderReminderList() {
    const list = document.getElementById("reminderList");
    const count = document.getElementById("reminderCount");

    if (!list || !count) {
        return;
    }

    const relevantTasks = reminderTasks
        .filter(task => getReminderCategory(task) !== null)
        .sort((a, b) => a.deadline.localeCompare(b.deadline));

    count.textContent = relevantTasks.length;

    list.replaceChildren();

    if (relevantTasks.length === 0) {
        const empty = document.createElement("p");
        empty.className = "reminder-empty";
        empty.textContent = "You're all caught up. No immediate deadlines!";
        list.appendChild(empty);
        return;
    }

    relevantTasks.forEach(task => {
        list.appendChild(createReminderElement(task));
    });
}


// ==========================================
// REMINDER PANEL SETUP
// ==========================================

function createReminderPanel() {
    if (document.getElementById("reminderPanel")) {
        return;
    }

    const panel = document.createElement("section");
    panel.id = "reminderPanel";
    panel.className = "reminder-panel";

    panel.innerHTML = `
        <div class="reminder-heading">
            <div>
                <p class="eyebrow">STAY ON TRACK</p>
                <h2>Study Reminders</h2>
                <p>Important deadlines that need your attention.</p>
            </div>

            <span class="reminder-count" id="reminderCount">0</span>
        </div>

        <div class="reminder-controls">
            <div>
                <strong id="notificationStatus">
                    Browser notifications are disabled
                </strong>
                <p id="notificationDescription">
                    Enable notifications to receive deadline alerts.
                </p>
            </div>

            <button type="button" id="notificationToggle">
                Enable Notifications
            </button>
        </div>

        <div id="reminderList" class="reminder-list">
            <p class="reminder-empty">Loading reminders...</p>
        </div>
    `;

    const accountBar = document.querySelector(".account-bar");

    if (accountBar) {
        accountBar.insertAdjacentElement("afterend", panel);
    } else {
        document.querySelector(".main-content")?.prepend(panel);
    }

    document.getElementById("notificationToggle")
        .addEventListener("click", toggleBrowserNotifications);

    updateNotificationControls();
}


// ==========================================
// NOTIFICATION CONTROLS
// ==========================================

function updateNotificationControls() {
    const button = document.getElementById("notificationToggle");
    const status = document.getElementById("notificationStatus");
    const description = document.getElementById("notificationDescription");

    if (!button || !status || !description) {
        return;
    }

    if (!("Notification" in window)) {
        status.textContent = "Notifications not supported";
        description.textContent =
            "This browser does not support desktop notifications.";
        button.disabled = true;
        button.textContent = "Unavailable";
        return;
    }

    if (Notification.permission === "denied") {
        status.textContent = "Notifications blocked";
        description.textContent =
            "Allow notifications for this site in your browser settings.";
        button.disabled = true;
        button.textContent = "Blocked by Browser";
        return;
    }

    if (notificationsAreEnabled()) {
        status.textContent = "Browser notifications are enabled";
        description.textContent =
            "StudyOS will alert you about important deadlines.";
        button.textContent = "Disable Notifications";
        button.classList.add("notifications-active");
        button.disabled = false;
        return;
    }

    status.textContent = "Browser notifications are disabled";
    description.textContent =
        "Enable notifications to receive deadline alerts.";
    button.textContent = "Enable Notifications";
    button.classList.remove("notifications-active");
    button.disabled = false;
}


async function toggleBrowserNotifications() {
    if (!("Notification" in window)) {
        alert("Your browser does not support notifications.");
        return;
    }

    if (notificationsAreEnabled()) {
        localStorage.setItem(REMINDER_ENABLED_KEY, "false");

        updateNotificationControls();
        return;
    }

    const permission = await Notification.requestPermission();

    if (permission === "granted") {
        localStorage.setItem(REMINDER_ENABLED_KEY, "true");

        updateNotificationControls();
        checkBrowserNotifications();

        alert("StudyOS notifications enabled!");
        return;
    }

    updateNotificationControls();

    if (permission === "denied") {
        alert(
            "Notifications were blocked. You can allow them in your browser settings."
        );
    }
}


// ==========================================
// LOAD TASKS AND CHECK REMINDERS
// ==========================================

async function loadReminderTasks() {
    try {
        const response = await fetch(
            `${REMINDER_API}/api/tasks`,
            {
                method: "GET",
                credentials: "include",
                headers: {
                    "Content-Type": "application/json"
                }
            }
        );

        if (!response.ok) {
            return;
        }

        const data = await response.json();

        reminderTasks = data.tasks || [];

        renderReminderList();
        checkBrowserNotifications();

    } catch (error) {
        console.error("StudyOS reminder error:", error);
    }
}


// ==========================================
// INITIALIZE REMINDERS
// ==========================================

function initializeReminders() {
    createReminderPanel();
    loadReminderTasks();

    updateNotificationControls();

    if (reminderCheckInterval) {
        clearInterval(reminderCheckInterval);
    }

    // Refresh reminders while the dashboard remains open.
    reminderCheckInterval = setInterval(() => {
        loadReminderTasks();
    }, 60000);

    // Refresh reminders when the user returns to the dashboard.
    document.addEventListener("visibilitychange", () => {
        if (!document.hidden) {
            loadReminderTasks();
        }
    });
}


document.addEventListener(
    "DOMContentLoaded",
    initializeReminders
);