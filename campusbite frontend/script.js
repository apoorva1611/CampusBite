
let points = 0;
let group = { name: "", members: [] };
let claimed = Number(localStorage.getItem("cbClaimed")) || 0;
let votes = JSON.parse(localStorage.getItem("cbVotes") || '{"Biryani":0,"Dosa":0,"Pizza":0,"Burger":0}');
let myVote = localStorage.getItem("cbMyVote") || "";
let claimedDeals = new Set(
    (localStorage.getItem("cbClaimedDeals") || "").split(",").filter(Boolean)
);
let examTimerInterval = null;
let examSeconds = 25 * 60;
let examPhase = "focus";

const money = n => "₹" + Number(n).toLocaleString("en-IN");

const API_BASE = "https://campusbite-api-botb.onrender.com";

let authToken = sessionStorage.getItem("cbToken") || "";
let currentStudent = JSON.parse(
    sessionStorage.getItem("cbStudent") || "null"
);

async function apiRequest(path, options = {}) {
    const headers = {};

    if (options.body !== undefined) {
        headers["Content-Type"] = "application/json";
    }

    if (authToken) {
        headers["Authorization"] = `Bearer ${authToken}`;
    }

    const response = await fetch(API_BASE + path, {
        method: options.method || "GET",
        headers,
        body: options.body === undefined
            ? undefined
            : JSON.stringify(options.body)
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.message || `Error ${response.status}`);
    }

    return data;
}

function showAccount() {
    let account = document.getElementById("campusAccount");

    if (!account) {
        account = document.createElement("div");
        account.id = "campusAccount";
        account.style.cssText =
            "position:fixed;top:75px;right:15px;z-index:1000;" +
            "background:white;padding:12px;border-radius:12px;" +
            "box-shadow:0 2px 12px #999;";

        document.body.appendChild(account);
    }

    if (currentStudent) {
        account.innerHTML = `
            <strong>Hi, ${escapeChatText(currentStudent.name)}!</strong>
            <button onclick="logoutStudent()">Logout</button>
        `;
    } else {
        account.innerHTML = `
            <button onclick="registerStudent()">Register</button>
            <button onclick="loginStudent()">Login</button>
        `;
    }
}

async function registerStudent() {
    const name = prompt("Enter your name:");
    if (!name) return;

    const email = prompt("Enter your email:");
    if (!email) return;

    const password = prompt("Create a password (minimum 8 characters):");
    if (!password) return;

    try {
        const result = await apiRequest("/api/register", {
            method: "POST",
            body: { name, email, password }
        });

        alert(result.message + " Please login.");
    } catch (error) {
        alert(error.message);
    }
}

async function loginStudent() {
    const email = prompt("Enter your registered email:");
    if (!email) return;

    const password = prompt("Enter your password:");
    if (!password) return;

    try {
        const result = await apiRequest("/api/login", {
            method: "POST",
            body: { email, password }
        });

        authToken = result.token;
        currentStudent = result.student;

        sessionStorage.setItem("cbToken", authToken);
        sessionStorage.setItem(
            "cbStudent",
            JSON.stringify(currentStudent)
        );

        showAccount();
        await Promise.all([
            loadBackendBudget(),
            loadBackendRewards(),
            loadCart(),
            loadOrderHistory(),
            currentGroupCode ? loadGroupSummary() : Promise.resolve()
        ]);

        alert("Welcome to CampusBite, " + currentStudent.name + "!");
    } catch (error) {
        alert(error.message);
    }
}

async function logoutStudent() {
    try {
        if (authToken) {
            await apiRequest("/api/logout", { method: "POST" });
        }
    } catch (error) {
        console.error(error);
    }

    authToken = "";
    currentStudent = null;

    sessionStorage.removeItem("cbToken");
    sessionStorage.removeItem("cbStudent");
    sessionStorage.removeItem("cbGroupCode");
    currentGroupCode = "";
    group = { name: "", members: [] };

    showAccount();
    renderCart(null);
    updateGroup();
    document.getElementById("memberName").value = "";

    document.getElementById("orderMessage").textContent = "";
    document.getElementById("orderHistoryList").textContent =
        "Please login first.";
    document.getElementById("dailyBudget").value = "";
    document.getElementById("budgetDisplay").textContent = money(0);
    document.getElementById("spentDisplay").textContent = money(0);
    document.getElementById("remainingDisplay").textContent = money(0);
    document.getElementById("budgetMessage").textContent =
        "Log in to set a daily budget and track today's orders.";
    document.getElementById("groupOrderMessage").textContent = "";

    points = 0;
    updatePoints();
    document.getElementById("rewardMessage").textContent =
        "Log in to view your rewards.";
    document.getElementById("rewardHistory").textContent =
        "Login to view your reward history.";
}


let backendFoods = [];


async function loadFoods() {
    const container = document.getElementById("foodCards");

    try {
        const result = await apiRequest("/api/foods");
        backendFoods = result.foods || [];

        container.innerHTML = backendFoods.map(food => `
            <article class="card">
                <img class="menu-food-image"
                     src="${foodImageFor(food.name)}"
                     alt="${escapeChatText(food.name)}"
                     loading="lazy">
                <h3>${escapeChatText(food.name)}</h3>
                <p>${money(food.price)}</p>
                <p>${escapeChatText(food.restaurant || "")}</p>

                <button onclick="addToCart(${Number(food.id)})">
                    Add to Cart +
                </button>

                <button onclick="addToGroup(${Number(food.id)})">
                    👥 Add to Group
                </button>
            </article>
        `).join("");
        renderComboOptions();

    } catch (error) {
        container.innerHTML =
            `<p>Unable to load food menu: ${escapeChatText(error.message)}</p>`;
        backendFoods = [];
        renderComboOptions();
    }
}

async function addToGroup(foodId) {
    if (!authToken) {
        alert("Please login first.");
        return;
    }

    if (!currentGroupCode) {
        alert("Please create or join a group first.");
        return;
    }

    try {
        await apiRequest(
            `/api/groups/${encodeURIComponent(currentGroupCode)}/items`,
            {
                method: "POST",
                body: {
                    food_id: foodId,
                    quantity: 1
                }
            }
        );

        await loadGroupSummary();

        alert("Food added to your group order!");

    } catch (error) {
        alert(error.message);
    }
}

function searchFood() {
    const value = document.getElementById("search").value.toLowerCase();

    document.querySelectorAll("#foodCards .card").forEach(card => {
        card.style.display =
            card.textContent.toLowerCase().includes(value) ? "" : "none";
    });
}

async function addToCart(foodId) {
    if (!authToken) {
        alert("Please login before adding food to your basket.");
        return;
    }

    try {
        await apiRequest("/api/cart/add", {
            method: "POST",
            body: { food_id: foodId, quantity: 1 }
        });

        await loadCart();
        alert("Food added to your basket!");

    } catch (error) {
        alert(error.message);
    }
}

async function loadCart() {
    if (!authToken) return;

    try {
        const result = await apiRequest("/api/cart");
        renderCart(result);
    } catch (error) {
        alert(error.message);
    }
}

async function updateCartQuantity(itemId, quantity) {
    if (!authToken || quantity < 1) return;

    try {
        await apiRequest(`/api/cart/${itemId}`, {
            method: "PUT",
            body: { quantity }
        });
        await loadCart();
    } catch (error) {
        document.getElementById("orderMessage").textContent = error.message;
    }
}

async function removeCartItem(itemId) {
    if (!authToken) return;

    try {
        await apiRequest(`/api/cart/${itemId}`, { method: "DELETE" });
        await loadCart();
    } catch (error) {
        document.getElementById("orderMessage").textContent = error.message;
    }
}
async function placeGroupOrder() {
    if (!authToken) {
        alert("Please login first.");
        return;
    }

    if (!currentGroupCode) {
        alert("Please create or join a group first.");
        return;
    }

    const confirmed = confirm(
        "Place this demo group order? This records orders but does not process payment."
    );

    if (!confirmed) return;

    try {
        const result = await apiRequest(
            `/api/groups/${encodeURIComponent(currentGroupCode)}/place`,
            { method: "POST" }
        );

        document.getElementById("groupOrderMessage").textContent =
            result.message + " Group code: " + result.group_code;

        document.getElementById("groupOrderSummary").textContent =
            "Group order successfully placed!";

        await Promise.all([
            loadGroupSummary(),
            loadOrderHistory(),
            loadBackendBudget(),
            loadBackendRewards()
        ]);

    } catch (error) {
        document.getElementById("groupOrderMessage").textContent =
            error.message;
    }
}

function renderCart(data) {
    const items = data?.items || [];
    const itemsContainer = document.getElementById("cartItems");

    itemsContainer.innerHTML = items.length
        ? items.map(item => `
            <div class="cart-item">
                <span>${escapeChatText(item.name)} × ${Number(item.quantity)} (${money(item.subtotal)})</span>
                <div class="cart-item-controls">
                    <button type="button"
                            aria-label="Decrease item quantity"
                            ${Number(item.quantity) <= 1 ? "disabled" : ""}
                            onclick="updateCartQuantity(${Number(item.cart_item_id)}, ${Number(item.quantity) - 1})">−</button>
                    <span>${Number(item.quantity)}</span>
                    <button type="button"
                            aria-label="Increase item quantity"
                            onclick="updateCartQuantity(${Number(item.cart_item_id)}, ${Number(item.quantity) + 1})">+</button>
                    <button type="button"
                            class="remove-cart-item"
                            aria-label="Remove item from basket"
                            onclick="removeCartItem(${Number(item.cart_item_id)})">Remove</button>
                </div>
            </div>
        `).join("")
        : authToken ? "No items added." : "Log in to view your basket.";

    document.getElementById("cartTotal").textContent =
        "Total: " + money(data?.total_amount || 0);
}

async function placeCampusOrder() {
    if (!authToken) {
        alert("Please login first.");
        return;
    }

    if (!confirm("Place this demo order? No payment will be processed.")) return;

    try {
        const result = await apiRequest("/api/orders/place", {
            method: "POST"
        });

        document.getElementById("orderMessage").textContent =
            result.message || "Order placed successfully!";

        await Promise.all([
            loadCart(),
            loadOrderHistory(),
            loadBackendBudget(),
            loadBackendRewards()
        ]);

    } catch (error) {
        document.getElementById("orderMessage").textContent =
            error.message;
    }
}


async function loadOrderHistory() {
    const container = document.getElementById("orderHistoryList");

    if (!authToken) {
        container.textContent = "Please login first.";
        return;
    }

    try {
        const result = await apiRequest("/api/orders");

        const orders = result.orders || [];

        if (!orders.length) {
            container.textContent = "No previous orders found.";
            return;
        }

        container.innerHTML = orders.map(order => `
            <article class="card">
                <h3>Order #${Number(order.id)}</h3>
                <p>Total: ${money(order.total_amount)}</p>
                <p>Status: ${escapeChatText(order.status || "Placed")}</p>
                <small>${escapeChatText(order.created_at || "")}</small>
                <ul class="order-items">
                    ${(order.items || []).map(item => `
                        <li>${escapeChatText(item.food_name)} × ${Number(item.quantity)} — ${money(Number(item.price) * Number(item.quantity))}</li>
                    `).join("")}
                </ul>
            </article>
        `).join("");

    } catch (error) {
        container.textContent = error.message;
    }
}


// BUDGET PLANNER

async function setBudget() {
    const value = Number(document.getElementById("dailyBudget").value);

    if (!Number.isFinite(value) || value <= 0) {
        document.getElementById("budgetMessage").textContent =
            "Enter a valid daily budget.";
        return;
    }

    if (!authToken) {
        document.getElementById("budgetMessage").textContent =
            "Please login first.";
        return;
    }

    try {
        await apiRequest("/api/budget", {
            method: "POST",
            body: { budget_amount: value }
        });

        await loadBackendBudget();

        document.getElementById("budgetMessage").textContent =
            "Daily budget saved successfully!";

    } catch (error) {
        document.getElementById("budgetMessage").textContent =
            error.message;
    }
}

async function loadBackendBudget() {
    const budgetDisplay = document.getElementById("budgetDisplay");
    const spentDisplay = document.getElementById("spentDisplay");
    const remainingDisplay = document.getElementById("remainingDisplay");

    try {
        const data = await apiRequest("/api/budget");

        const budget = Number(data.daily_budget || 0);

        document.getElementById("dailyBudget").value = budget;
        budgetDisplay.textContent = money(budget);
        spentDisplay.textContent = money(data.spent_today || 0);
        remainingDisplay.textContent = money(data.remaining_budget || 0);

        document.getElementById("budgetMessage").textContent =
            data.budget_exceeded
                ? "⚠️ You have exceeded your daily budget!"
                : "You're within your daily budget.";

    } catch (error) {
        document.getElementById("dailyBudget").value = "";
        budgetDisplay.textContent = money(0);
        spentDisplay.textContent = money(0);
        remainingDisplay.textContent = money(0);
        document.getElementById("budgetMessage").textContent =
            error.message;
    }
}


let currentGroupCode = sessionStorage.getItem("cbGroupCode") || "";

async function createGroup() {
    if (!authToken) {
        alert("Please login first.");
        return;
    }

    try {
        const result = await apiRequest("/api/groups", {
            method: "POST"
        });

        currentGroupCode = result.group.group_code;
        document.getElementById("groupCodeDisplay").textContent =
            currentGroupCode;
        sessionStorage.setItem("cbGroupCode", currentGroupCode);

        await loadGroupSummary();

        alert("Group created! Share this code with your friends: " +
            currentGroupCode);

    } catch (error) {
        alert(error.message);
    }
}

async function joinGroup() {
    if (!authToken) {
        alert("Please login first.");
        return;
    }

    const input = document.getElementById("memberName");
    const code = input.value.trim().toUpperCase();

    if (!code) {
        document.getElementById("groupOrderMessage").textContent =
            "Enter a group code to join.";
        return;
    }

    try {
        await apiRequest("/api/groups/join", {
            method: "POST",
            body: { group_code: code }
        });

        currentGroupCode = code;
        sessionStorage.setItem("cbGroupCode", currentGroupCode);

        await loadGroupSummary();

        document.getElementById("groupOrderMessage").textContent =
            "Successfully joined the group.";
        document.getElementById("groupCodeDisplay").textContent =
            currentGroupCode;
        input.value = "";

    } catch (error) {
        document.getElementById("groupOrderMessage").textContent =
            error.message;
    }
}

async function loadGroupSummary() {
    if (!currentGroupCode) return;

    try {
        const data = await apiRequest(
            `/api/groups/${encodeURIComponent(currentGroupCode)}`
        );

        updateGroup(data);

    } catch (error) {
        document.getElementById("groupTitle").textContent =
            error.message;
    }
}

function updateGroup(data = null) {
    if (!data) {
        document.getElementById("groupTitle").textContent =
            currentGroupCode ? "Group " + currentGroupCode : "No active group";

        document.getElementById("groupCodeDisplay").textContent =
            currentGroupCode || "Not created";
        document.getElementById("memberCount").textContent = "0 friends";
        document.getElementById("memberList").innerHTML = "";
        document.getElementById("groupOrderSummary").textContent =
            "No items added yet.";
        return;
    }

    group.name = "Group " + data.group_code;
    group.members = data.members || [];
    const items = data.items || [];

    document.getElementById("groupTitle").textContent =
        "Group " + data.group_code;

    document.getElementById("memberCount").textContent =
        data.member_count + " members";

    document.getElementById("memberList").innerHTML =
        group.members.map(member =>
            `<li>${escapeChatText(member.student_name)}</li>`
        ).join("");

    document.getElementById("groupCodeDisplay").textContent =
        data.group_code;

    document.getElementById("groupOrderSummary").innerHTML = `
        <p><strong>Total:</strong> ${money(data.total_amount)}</p>
        <p><strong>Equal share per member:</strong> ${money(data.equal_share_per_member)}</p>
        <h4>Items</h4>
        ${items.length
            ? `<ul class="group-order-items">${items.map(item => `
                <li>${escapeChatText(item.food_name)} × ${Number(item.quantity)} — ${money(item.subtotal)} (added by ${escapeChatText(item.student_name)})</li>
            `).join("")}</ul>`
            : "<p>No items added yet.</p>"
        }
        <h4>Member totals</h4>
        <ul class="group-order-items">${group.members.map(member => `
            <li>${escapeChatText(member.student_name)}: ${money(member.contribution)}</li>
        `).join("")}</ul>
    `;
}

// CAMPUS REWARDS

async function loadBackendRewards() {
    if (!authToken) {
        points = 0;
        updatePoints();
        document.getElementById("rewardHistory").textContent =
            "Login to view your reward history.";
        return;
    }

    try {
        const data = await apiRequest("/api/rewards");

        points = Number(data.total_points || 0);
        updatePoints();

        const history = document.getElementById("rewardHistory");

        if (history) {
            const transactions = data.transactions || [];

            history.innerHTML = transactions.length
                ? transactions.map(item => `
                    <div class="reward-transaction">
                        <p><strong>+${Number(item.points)} points</strong></p>
                        <p>${escapeChatText(item.reason || "Order reward")}</p>
                        <small>${escapeChatText(item.created_at || "")}</small>
                    </div>
                `).join("")
                : "<p>No reward transactions yet.</p>";
        }

    } catch (error) {
        document.getElementById("rewardMessage").textContent =
            error.message;
    }
}

function updatePoints() {
    document.getElementById("points").textContent = points;
}

// ZERO WASTE
function renderClaimedDeals() {
    document.querySelectorAll("[data-deal-id]").forEach(button => {
        const isClaimed = claimedDeals.has(button.dataset.dealId);
        button.disabled = isClaimed;
        button.textContent = isClaimed ? "✓ Demo Claimed" : "Claim Deal";
    });

    document.getElementById("claimedCount").textContent = claimed;
}

function claimDeal(dealId) {
    if (claimedDeals.has(dealId)) return;

    claimedDeals.add(dealId);
    claimed++;
    localStorage.setItem("cbClaimed", claimed);
    localStorage.setItem("cbClaimedDeals", Array.from(claimedDeals).join(","));
    renderClaimedDeals();
}

// SMART COMBO BUILDER
function renderComboOptions() {
    const container = document.getElementById("comboOptions");

    if (!backendFoods.length) {
        container.textContent = "The food menu is unavailable right now.";
        return;
    }

    container.innerHTML = backendFoods.map(food => `
        <label>
            <input type="checkbox"
                   class="food"
                   value="${Number(food.price)}"
                   data-name="${escapeChatText(food.name).replace(/"/g, "&quot;")}">
            ${escapeChatText(food.name)} — ${escapeChatText(food.restaurant || "")} ${money(food.price)}
        </label>
    `).join("");
}

function buildCombo() {
    const budget = Number(document.getElementById("comboBudget").value);
    const foods = document.querySelectorAll("#comboOptions .food:checked");
    let result = document.getElementById("comboResult");

    if (!Number.isFinite(budget) || budget <= 0) {
        result.textContent = "Please enter a valid budget.";
        return;
    }

    if (foods.length === 0) {
        result.textContent = "Please select food items.";
        return;
    }

    let total = 0;
    let names = [];

    foods.forEach(food => {
        total += Number(food.value);
        names.push(food.dataset.name);
    });

    result.innerHTML = `
        <h3>Your Food Combo 🎉</h3>
        <p>Selected: ${names.map(escapeChatText).join(", ")}</p>
        <p>Total Price: ${money(total)}</p>
        <p>Remaining Budget: ${money(budget-total)}</p>
        <h3>${total <= budget ? "Great! Your combo fits your budget." : "Your combo exceeds your budget!"}</h3>
    `;
}

// FOOD MOOD
function showMood(mood) {
    const preferences = {
        happy: { terms: ["burger", "pizza", "roll"], description: "A treat to brighten your day" },
        tired: { terms: ["dosa", "rice", "biryani"], description: "A filling pick-me-up" },
        stressed: { terms: ["dosa", "biryani", "rice"], description: "A comforting meal" },
        focused: { terms: ["biryani", "rice", "roll"], description: "A satisfying study meal" }
    };

    const preference = preferences[mood];
    const result = document.getElementById("moodResult");

    if (!preference) {
        result.textContent = "Choose one of the moods above.";
        return;
    }

    const food = backendFoods.find(item =>
        preference.terms.some(term => item.name.toLowerCase().includes(term))
    );

    result.textContent = food
        ? `${preference.description}: ${food.name} at ${food.restaurant} — ${money(food.price)}.`
        : "The food menu is unavailable right now. Please try again later.";
}

// CAMPUS POLL
function renderPollResults() {
    const pollFoods = Object.keys(votes);
    const total = pollFoods.reduce((sum, food) => sum + Number(votes[food] || 0), 0);
    const summary = pollFoods.map(food => {
        const percentage = total
            ? Math.round(Number(votes[food] || 0) / total * 100)
            : 0;
        return `${food}: ${percentage}%`;
    }).join(" | ");

    document.getElementById("pollResult").textContent = myVote
        ? `Your vote: ${myVote} | ${summary}`
        : `Cast your vote! | ${summary}`;
}

function vote(food) {
    if (!Object.prototype.hasOwnProperty.call(votes, food)) return;

    if (myVote) {
        renderPollResults();
        return;
    }

    votes[food]++;
    myVote = food;

    localStorage.setItem("cbVotes", JSON.stringify(votes));
    localStorage.setItem("cbMyVote", myVote);
    renderPollResults();
}

// EXAM MODE
function updateExamTimer() {
    const minutes = String(Math.floor(examSeconds / 60)).padStart(2, "0");
    const seconds = String(examSeconds % 60).padStart(2, "0");
    document.getElementById("examTimer").textContent =
        `${minutes}:${seconds}`;
}

function examMode() {
    const button = document.getElementById("examModeToggle");

    if (examTimerInterval) {
        clearInterval(examTimerInterval);
        examTimerInterval = null;
        button.textContent = `Resume ${examPhase === "focus" ? "Focus Session" : "Break"}`;
        document.getElementById("examMessage").textContent =
            `${examPhase === "focus" ? "Focus session" : "Break"} paused.`;
        return;
    }

    button.textContent = "Pause Session";
    document.getElementById("examMessage").textContent =
        examPhase === "focus" ? "Stay focused — you can pause at any time." : "Take a five-minute break.";

    examTimerInterval = setInterval(() => {
        examSeconds--;
        updateExamTimer();

        if (examSeconds <= 0) {
            clearInterval(examTimerInterval);
            examTimerInterval = null;

            if (examPhase === "focus") {
                examPhase = "break";
                examSeconds = 5 * 60;
                button.textContent = "Start Break";
                document.getElementById("examMessage").textContent =
                    "Focus session complete. Take a five-minute break.";
            } else {
                examPhase = "focus";
                examSeconds = 25 * 60;
                button.textContent = "Start Focus Session";
                document.getElementById("examMessage").textContent =
                    "Break complete. Ready for another focus session?";
            }

            updateExamTimer();
        }
    }, 1000);
}

function resetExamMode() {
    if (examTimerInterval) {
        clearInterval(examTimerInterval);
        examTimerInterval = null;
    }

    examPhase = "focus";
    examSeconds = 25 * 60;
    updateExamTimer();
    document.getElementById("examModeToggle").textContent =
        "Start Focus Session";
    document.getElementById("examMessage").textContent =
        "A 25-minute focus session followed by a 5-minute break.";
}

// INITIAL DISPLAY
async function init() {
    document.getElementById("budgetDisplay").textContent = money(0);
    document.getElementById("spentDisplay").textContent = money(0);
    document.getElementById("remainingDisplay").textContent = money(0);
    document.getElementById("budgetMessage").textContent = authToken
        ? "Loading your daily budget..."
        : "Log in to set a daily budget and track today's orders.";
    updateGroup();
    updatePoints();
    showAccount();
    renderClaimedDeals();
    renderPollResults();
    updateExamTimer();

    await loadFoods();

    if (authToken) {
        await Promise.all([
            loadCart(),
            loadBackendBudget(),
            loadBackendRewards(),
            currentGroupCode ? loadGroupSummary() : Promise.resolve()
        ]);
    }

    displayFavorites();
}

init();

// SMART FOOD RECOMMENDATIONS
const campusFoods = [
    {
        name: "Masala Dosa",
        price: 60,
        category: "South Indian",
        image: "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=500"
    },
    {
        name: "Idli Sambar",
        price: 40,
        category: "South Indian",
        image: "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=500"
    },
    {
        name: "Veg Sandwich",
        price: 70,
        category: "Snacks",
        image: "https://images.unsplash.com/photo-1528735602780-2552fd46c7af?w=500"
    },
    {
        name: "Cheese Burger",
        price: 100,
        category: "Fast Food",
        image: "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=500"
    },
    {
        name: "Veg Pizza",
        price: 150,
        category: "Fast Food",
        image: "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=500"
    },
    {
        name: "Veg Biryani",
        price: 120,
        category: "Meals",
        image: "https://images.unsplash.com/photo-1512058564366-18510be2db19?w=500"
    },
    {
        name: "French Fries",
        price: 80,
        category: "Snacks",
        image: "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=500"
    },
    {
        name: "Pasta",
        price: 110,
        category: "Fast Food",
        image: "https://images.unsplash.com/photo-1473093295043-cdd812d0e601?w=500"
    },
    {
        name: "Fresh Juice",
        price: 50,
        category: "Drinks",
        image: "https://images.unsplash.com/photo-1600271886742-f049cd451bba?w=500"
    },
    {
        name: "Milkshake",
        price: 90,
        category: "Drinks",
        image: "https://images.unsplash.com/photo-1572490122747-3968b75cc699?w=500"
    }
];

function foodImageFor(name) {
    const foodName = String(name).toLowerCase();
    let imageFood;

    if (foodName.includes("burger")) {
        imageFood = "Cheese Burger";
    } else if (foodName.includes("biryani")) {
        imageFood = "Veg Biryani";
    } else if (foodName.includes("rice")) {
        return "https://images.unsplash.com/photo-1603133872878-684f208fb84b?w=500";
    } else if (foodName.includes("dosa")) {
        imageFood = "Masala Dosa";
    } else if (foodName.includes("roll") || foodName.includes("sandwich")) {
        imageFood = "Veg Sandwich";
    } else if (foodName.includes("pizza")) {
        imageFood = "Veg Pizza";
    } else if (foodName.includes("juice")) {
        imageFood = "Fresh Juice";
    } else if (foodName.includes("milkshake")) {
        imageFood = "Milkshake";
    } else {
        imageFood = "Idli Sambar";
    }

    return campusFoods.find(food => food.name === imageFood).image;
}

async function recommendFood() {
    const budget = Number(
        document.getElementById("recommendBudget").value
    );
    const result = document.getElementById("recommendResult");

    if (!Number.isFinite(budget) || budget <= 0) {
        result.textContent = "Please enter a valid budget.";
        return;
    }

    result.textContent = "Finding foods within your budget...";

    try {
        const data = await apiRequest("/api/recommend", {
            method: "POST",
            body: { budget }
        });
        const recommendations = data.recommendations || [];

        if (!recommendations.length) {
            result.textContent = "No food found within your budget.";
            return;
        }

        result.innerHTML = `
            <h3>🎉 Recommended Food</h3>
            <div class="cards recommendation-cards">
                ${recommendations.map(food => `
                    <article class="card">
                        <img src="${foodImageFor(food.name)}"
                             alt="${escapeChatText(food.name)}"
                             loading="lazy">
                        <h4>${escapeChatText(food.name)}</h4>
                        <p>${money(food.price)}</p>
                        <small>${escapeChatText(food.restaurant || "")}</small>
                    </article>
                `).join("")}
            </div>
            <p>Found ${recommendations.length} choices!</p>
        `;
    } catch (error) {
        result.textContent = error.message;
    }
}
// ==================================
// CAMPUSBITE AI FOOD ASSISTANT
// ==================================


function toggleCampusAssistant() {
    const assistantWindow = document.getElementById("assistantWindow");
    const assistantToggle = document.getElementById("assistantToggle");
    const isOpen = assistantWindow.classList.toggle("active");
    assistantToggle.setAttribute("aria-expanded", String(isOpen));

    if (isOpen) {
        document.getElementById("assistantQuestion").focus();
    } else {
        assistantToggle.focus();
    }
}

async function askCampusAssistant() {
    const input = document.getElementById("assistantQuestion");
    const messages = document.getElementById("chatMessages");
    const status = document.getElementById("assistantStatus");

    const question = input.value.trim();

    if (!question) return;

    messages.innerHTML +=
        `<p class="user-message">${escapeChatText(question)}</p>`;

    input.value = "";
    status.textContent = "CampusBite Assistant is thinking...";

    try {
        const data = await apiRequest("/api/chat-recommend", {
            method: "POST",
            body: { message: question }
        });

        const reply = data.message || data.reply ||
            "Here are your food recommendations!";
        const recommendations = Array.isArray(data.recommendations)
            ? data.recommendations
            : [];
        const recommendationLines = recommendations.map(item => {
            const details = [
                item.restaurant,
                money(item.price),
                item.rating ? `Rating ${item.rating}/5` : ""
            ].filter(Boolean).map(escapeChatText);
            return `🍽️ ${escapeChatText(item.name)} — ${details.join(" · ")}`;
        });

        messages.innerHTML += `
            <p class="bot-message">
                ${escapeChatText(reply)}
                ${recommendationLines.length
                    ? `<br><br>${recommendationLines.join("<br>")}`
                    : ""
                }
            </p>
        `;

        status.textContent = "";

    } catch (error) {
        messages.innerHTML +=
            `<p class="bot-message">
                Sorry! I couldn't process your request.
                Please try again.
            </p>`;

        status.textContent = error.message;
    }

    messages.scrollTop = messages.scrollHeight;
}


function escapeChatText(text) {
    const div = document.createElement("div");
    div.textContent = String(text);
    return div.innerHTML;
}


// ==================================
// 3. ORDER TRACKING DEMO
// ==================================

function showOrderStatus() {
    const stages = [
        "📝 Your order has been placed.",
        "👨‍🍳 Restaurant is preparing your food.",
        "🛵 Your food is out for delivery.",
        "🎉 Your food has been delivered!"
    ];

    const stage = Number(
        document.getElementById("orderStage").value
    );

    document.getElementById("orderStatus").textContent =
        stages[stage];
}


// ==================================
// 4. SAVE FAVOURITE FOOD
// ==================================

function saveFavorite() {
    const input = document.getElementById("favoriteFood");
    const food = input.value.trim();

    if (!food) {
        alert("Please enter a food name.");
        return;
    }

    let favorites = JSON.parse(
        localStorage.getItem("campusFavorites") || "[]"
    );

    if (favorites.some(item =>
        item.toLowerCase() === food.toLowerCase()
    )) {
        alert("This food is already in your favourites!");
        return;
    }

    favorites.push(food);

    localStorage.setItem(
        "campusFavorites",
        JSON.stringify(favorites)
    );

    input.value = "";
    displayFavorites();
}

function displayFavorites() {
    const favorites = JSON.parse(
        localStorage.getItem("campusFavorites") || "[]"
    );

    const list = document.getElementById("favoriteList");

    if (!list) return;

    list.innerHTML = favorites.map(food =>
        `<p>❤️ ${escapeChatText(food)}</p>`
    ).join("");
}

displayFavorites();