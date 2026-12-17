
const API_URL = "http://127.0.0.1:8000";

let currentRole = "";
let currentUser = null;

const activities = [
    { name: "Kathputli", emoji: "🪆", description: "Learn traditional Rajasthani puppet art." },
    { name: "Bharatanatyam", emoji: "💃", description: "Explore the classical dance of Tamil Nadu." },
    { name: "Kathak", emoji: "🩰", description: "Learn graceful spins and rhythmic movements." },
    { name: "Kuchipudi", emoji: "🌸", description: "Discover the classical dance of Andhra Pradesh." },
    { name: "Odissi", emoji: "🪷", description: "Explore the traditional dance of Odisha." },
    { name: "Bhangra", emoji: "🥁", description: "Enjoy the energetic folk dance of Punjab." },
    { name: "Garba", emoji: "🪔", description: "Discover the traditional dance of Gujarat." },
    { name: "Rangoli", emoji: "🎨", description: "Create beautiful traditional rangoli designs." },
    { name: "Madhubani Painting", emoji: "🖌️", description: "Learn the folk painting of Bihar." },
    { name: "Pottery", emoji: "🏺", description: "Learn to make beautiful clay objects." },
    { name: "Warli Painting", emoji: "🖼️", description: "Explore traditional tribal art of Maharashtra." }
];

// ---------------- PAGE NAVIGATION ----------------

function hideAllPages() {
    document.querySelectorAll(".opening, .page").forEach(page => {
        page.classList.add("hidden");
    });
}

function showSection(id) {
    hideAllPages();

    const page = document.getElementById(id);
    if (page) page.classList.remove("hidden");

    window.scrollTo({ top: 0, behavior: "smooth" });
}

function enterWebsite() {
    showSection("accountChoice");
}

function chooseRole(role) {
    currentRole = role;

    document.getElementById("authTitle").textContent =
        role === "student" ? "Student Account" : "Teacher Account";

    document.getElementById("authMessage").textContent = "";

    document.getElementById("registerForm").reset();
    document.getElementById("loginForm").reset();

    document.getElementById("teacherActivityField")
        .classList.toggle("hidden", role !== "teacher");

    document.getElementById("regActivity").required = role === "teacher";

    showSection("authPage");
    showRegister();
}

function showRegister() {
    document.getElementById("registerForm").classList.remove("hidden");
    document.getElementById("loginForm").classList.add("hidden");
    document.getElementById("authMessage").textContent = "";
    setActiveTab("register");
}

function showLogin() {
    document.getElementById("registerForm").classList.add("hidden");
    document.getElementById("loginForm").classList.remove("hidden");
    document.getElementById("authMessage").textContent = "";
    setActiveTab("login");
}

function setActiveTab(which) {
    document.getElementById("registerTab")
        .classList.toggle("active", which === "register");

    document.getElementById("loginTab")
        .classList.toggle("active", which === "login");
}

function backToRoles() {
    showSection("accountChoice");
}

function goBack() {
    if (!currentUser) {
        showSection("accountChoice");
    } else if (currentRole === "student") {
        showSection("studentDashboard");
    } else {
        showSection("teacherDashboard");
    }
}

function logout() {
    currentUser = null;
    currentRole = "";
    localStorage.removeItem("icmsToken");
    showSection("accountChoice");
}

// ---------------- API HELPERS ----------------

function getToken() {
    return localStorage.getItem("icmsToken");
}

async function apiRequest(url, options = {}) {
    const headers = options.headers || {};

    if (getToken()) {
        headers.Authorization = "Bearer " + getToken();
    }

    options.headers = headers;

    const response = await fetch(API_URL + url, options);

    let data = {};
    try {
        data = await response.json();
    } catch (error) {
        data = {};
    }

    if (!response.ok) {
        throw new Error(data.detail || "Something went wrong.");
    }

    return data;
}

function showMessage(message, isError = true) {
    const box = document.getElementById("authMessage");
    box.textContent = message;
    box.style.color = isError ? "#a13d55" : "#28734b";
}

// ---------------- PAGE LOAD ----------------

document.addEventListener("DOMContentLoaded", function () {

    // Fill teacher activity dropdown
    const activitySelect = document.getElementById("regActivity");

    activities.forEach(activity => {
        const option = document.createElement("option");
        option.value = activity.name;
        option.textContent = activity.name;
        activitySelect.appendChild(option);
    });

    renderActivities();

    // ---------------- REGISTRATION ----------------

    document.getElementById("registerForm")
        .addEventListener("submit", async function (event) {

            event.preventDefault();

            const account = {
                name: document.getElementById("regName").value.trim(),
                age: Number(document.getElementById("regAge").value),
                phone: document.getElementById("regPhone").value.trim(),
                email: document.getElementById("regEmail").value.trim(),
                username: document.getElementById("regUsername").value.trim(),
                password: document.getElementById("regPassword").value,
                role: currentRole,
                activity: currentRole === "teacher"
                    ? document.getElementById("regActivity").value
                    : ""
            };

            try {
                await apiRequest("/register", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(account)
                });

                document.getElementById("registerForm").reset();
                showLogin();
                showMessage("Registration successful! Please log in.", false);

            } catch (error) {
                showMessage(error.message);
            }
        });

    // ---------------- LOGIN ----------------

    document.getElementById("loginForm")
        .addEventListener("submit", async function (event) {

            event.preventDefault();

            const username = document.getElementById("loginUsername").value.trim();
            const password = document.getElementById("loginPassword").value;

            try {
                const data = await apiRequest("/login", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        username: username,
                        password: password,
                        role: currentRole
                    })
                });

                localStorage.setItem("icmsToken", data.access_token);
                currentUser = data.user;

                if (currentRole === "student") {
                    document.getElementById("studentName").textContent =
                        currentUser.name;
                    showSection("studentDashboard");
                } else {
                    document.getElementById("teacherName").textContent =
                        currentUser.name;
                    showSection("teacherDashboard");
                    displayTeacherMessages();
                }

            } catch (error) {
                showMessage(error.message);
            }
        });

    // ---------------- VIDEO UPLOAD ----------------

    const videoForm = document.getElementById("teacherVideoForm");

    if (videoForm) {
        videoForm.addEventListener("submit", async function (event) {
            event.preventDefault();

            if (!currentUser || currentRole !== "teacher") {
                alert("Please log in as a teacher.");
                return;
            }

            const file = document.getElementById("videoFile").files[0];

            if (!file || !file.type.startsWith("video/")) {
                alert("Please select a valid video file.");
                return;
            }

            const formData = new FormData();
            formData.append("title", document.getElementById("videoTitle").value);
            formData.append("description", document.getElementById("videoDescription").value);
            formData.append("activity", document.getElementById("videoActivity").value);
            formData.append("file", file);

            try {
                await apiRequest("/videos/upload", {
                    method: "POST",
                    body: formData
                });

                document.getElementById("videoUploadMessage").textContent =
                    "Video uploaded successfully! 🎉";

                videoForm.reset();

            } catch (error) {
                document.getElementById("videoUploadMessage").textContent =
                    error.message;
            }
        });
    }
});

// ---------------- DISPLAY ACTIVITIES ----------------

function renderActivities() {
    const grid = document.getElementById("activityGrid");
    if (!grid) return;

    grid.innerHTML = "";

    activities.forEach((activity, index) => {
        const card = document.createElement("article");
        card.className = "activity-card";

        const emoji = document.createElement("div");
        emoji.className = "activity-emoji";
        emoji.textContent = activity.emoji;

        const title = document.createElement("h3");
        title.textContent = activity.name;

        const description = document.createElement("p");
        description.textContent = activity.description;

        const button = document.createElement("button");
        button.className = "primary-btn";
        button.type = "button";
        button.textContent = "Find a Teacher";
        button.addEventListener("click", () => openActivity(index));

        card.append(emoji, title, description, button);
        grid.appendChild(card);
    });
}

// ---------------- FIND TEACHERS ----------------

async function openActivity(index) {
    const activity = activities[index];

    document.getElementById("activityInfo").innerHTML =
        `<h1>${activity.emoji} ${activity.name}</h1>
         <p>${activity.description}</p>`;

    const teacherList = document.getElementById("teacherList");
    teacherList.innerHTML = "<p>Finding teachers...</p>";

    showSection("activityDetails");

    displayActivityVideos(activity.name);

    try {
        const teachers = await apiRequest(
            "/teachers/" + encodeURIComponent(activity.name)
        );

        teacherList.innerHTML = "";

        if (!teachers.length) {
            teacherList.innerHTML =
                "<p>No teacher registered for this activity yet.</p>";
            return;
        }

        teachers.forEach(teacher => {
            const card = document.createElement("article");
            card.className = "teacher-card";

            const heading = document.createElement("h3");
            heading.textContent = "🧑‍🏫 " + teacher.name;

            const subject = document.createElement("p");
            subject.textContent = "Activity: " + teacher.activity;

            const phone = document.createElement("p");
            phone.textContent = "Phone: " + (teacher.phone || "Not available");

            const email = document.createElement("p");
            email.textContent = "Email: " + (teacher.email || "Not available");

            const messageButton = document.createElement("button");
            messageButton.type = "button";
            messageButton.textContent = "💬 Message Teacher";
            messageButton.addEventListener("click", () => sendTeacherMessage(teacher));

            card.append(heading, subject, phone, email, messageButton);
            teacherList.appendChild(card);
        });

    } catch (error) {
        teacherList.innerHTML =
            "<p>Unable to connect to the backend. Check that the backend server is running.</p>";
        console.error(error);
    }
}

// ---------------- TEACHER VIDEO LIST ----------------

async function displayActivityVideos(activityName) {
    const container = document.getElementById("activityVideos");
    container.innerHTML = "<p>Loading videos...</p>";

    try {
        const videos = await apiRequest(
            "/videos/" + encodeURIComponent(activityName)
        );

        container.innerHTML = "";

        if (!videos.length) {
            container.innerHTML = "<p>No videos uploaded for this activity yet.</p>";
            return;
        }

        videos.forEach(video => {
            const card = document.createElement("div");
            card.className = "uploaded-video";

            const heading = document.createElement("h3");
            heading.textContent = video.title;

            const description = document.createElement("p");
            description.textContent = video.description || "";

            const teacher = document.createElement("p");
            teacher.textContent = "Teacher: " +
                (video.teacher_name || video.teacherName || "Cultural teacher");

            const player = document.createElement("video");
            player.controls = true;

            const videoPath = video.filename || video.file_url;
            if (videoPath) {
                player.src = videoPath.startsWith("http")
                    ? videoPath
                    : API_URL + "/uploads/" + encodeURIComponent(videoPath);
            }

            card.append(heading, description, teacher, player);
            container.appendChild(card);
        });

    } catch (error) {
        container.innerHTML = "<p>Could not load videos.</p>";
        console.error(error);
    }
}

// ---------------- STUDENT SENDS MESSAGE ----------------

async function sendTeacherMessage(teacher) {
    const message = prompt("Enter your message to " + teacher.name + ":");

    if (!message || !message.trim()) return;

    try {
        await apiRequest("/messages", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                teacher_id: teacher.id,
                activity: teacher.activity,
                message: message.trim()
            })
        });

        alert("Your message has been sent! 💌");

    } catch (error) {
        alert("Message could not be sent: " + error.message);
    }
}

// ---------------- TEACHER READS MESSAGES ----------------

async function displayTeacherMessages() {
    const container = document.getElementById("teacherMessages");
    if (!container) return;

    container.innerHTML = "<p>Loading messages...</p>";

    try {
        const messages = await apiRequest("/messages");

        container.innerHTML = "";

        if (!messages.length) {
            container.innerHTML = "<p>No messages yet.</p>";
            return;
        }

        messages.forEach(message => {
            const card = document.createElement("div");
            card.className = "message-card";

            const student = document.createElement("h3");
            student.textContent = "👩‍🎓 " + message.student_name;

            const activity = document.createElement("p");
            activity.textContent = "Activity: " + message.activity;

            const content = document.createElement("p");
            content.textContent = "Message: " + message.message;

            const replyText = document.createElement("p");
            replyText.textContent = message.reply
                ? "Your reply: " + message.reply
                : "Not replied yet.";

            card.append(student, activity, content, replyText);

            if (currentRole === "teacher" && !message.reply) {
                const button = document.createElement("button");
                button.type = "button";
                button.textContent = "Reply";

                button.addEventListener("click", async function () {
                    const answer = prompt("Enter your reply:");
                    if (!answer || !answer.trim()) return;

                    try {
                        await apiRequest(
                            "/messages/" + message.id + "/reply",
                            {
                                method: "POST",
                                headers: { "Content-Type": "application/json" },
                                body: JSON.stringify({ reply: answer.trim() })
                            }
                        );

                        alert("Reply sent!");
                        displayTeacherMessages();

                    } catch (error) {
                        alert("Could not send reply: " + error.message);
                    }
                });

                card.appendChild(button);
            }

            container.appendChild(card);
        });

    } catch (error) {
        container.innerHTML = "<p>Could not load messages.</p>";
        console.error(error);
    }
}
