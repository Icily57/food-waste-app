// Add JS hereconst API_BASE_URL = '/api'; // Update if using a different port

document.addEventListener('DOMContentLoaded', () => {
    fetchInventory();
    
    // Initialize IntaSend payment button
    new window.IntaSend({
        publishKey: "your_intasend_publishable_key"
    });
});

// === Add Pantry Item ===
document.getElementById('add-item-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const item_name = document.getElementById('item-name').value;
    const quantity = document.getElementById('quantity').value;
    const expiry_date = document.getElementById('expiry-date').value;

    await fetch(`${API_BASE_URL}/inventory`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'User-ID': 'anonymous_user' // Simple user ID for this demo
        },
        body: JSON.stringify({ item_name, quantity, expiry_date })
    });

    document.getElementById('add-item-form').reset();
    fetchInventory();
});

// === Pantry-based Recipe Suggestion ===
document.getElementById('suggest-recipe-btn').addEventListener('click', async () => {
    const inventoryList = await (await fetch(`${API_BASE_URL}/inventory`, {headers: {'User-ID': 'anonymous_user'}})).json();
    const ingredients = inventoryList.map(item => item.item_name);

    const response = await fetch(`${API_BASE_URL}/suggest-recipes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ingredients })
    });
    const result = await response.json();
    document.getElementById('recipe-results').innerText = result.recipes || result.error;
});

// === Analyze Image Upload ===
document.getElementById('analyze-photo-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const imageFile = document.getElementById('food-image').files[0];
    const formData = new FormData();
    formData.append('image', imageFile);

    const response = await fetch(`${API_BASE_URL}/analyze-image`, {
        method: 'POST',
        body: formData
    });
    const result = await response.json();
    document.getElementById('analysis-results').innerText = result.result || result.error;
});

// === Fetch Pantry Inventory ===
async function fetchInventory() {
    const response = await fetch(`${API_BASE_URL}/inventory`, {headers: {'User-ID': 'anonymous_user'}});
    const items = await response.json();
    const list = document.getElementById('inventory-list');
    list.innerHTML = '';
    items.forEach(item => {
        const li = document.createElement('li');
        li.innerText = `${item.item_name} (${item.quantity}) - Expires: ${item.expiry_date || 'N/A'}`;
        list.appendChild(li);
    });
}

// === AI Recipe Suggestion with Text & Image ===
async function suggestAIRecipe() {
    const ingredients = prompt("Enter ingredients (comma separated):");
    if (!ingredients) return;

    // Step 1: Get AI Recipe Text
    const textResponse = await fetch("/api/generate-text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: `Suggest a recipe using these ingredients: ${ingredients}` }),
    });

    const textData = await textResponse.json();
    const recipeText = textData.text || textData.error;

    // Step 2: Generate Recipe Image
    const imageResponse = await fetch("/api/generate-image", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: `A delicious dish made with ${ingredients}` }),
    });

    const imageData = await imageResponse.json();

    // Step 3: Show Results
    const resultsDiv = document.getElementById("recipe-results");
    resultsDiv.innerHTML = `<h3>🍴 AI Recipe Suggestion</h3><p>${recipeText}</p>`;

    if (imageData.url) {
        const img = document.createElement("img");
        img.src = imageData.url;
        img.style.maxWidth = "400px";
        img.style.borderRadius = "12px";
        img.style.marginTop = "10px";
        resultsDiv.appendChild(img);
    }
}

async function generateAIRecipe() {
    const prompt = document.getElementById("recipe-prompt").value;
    const resultsDiv = document.getElementById("recipe-results");
    resultsDiv.innerHTML = "⏳ Generating recipe...";

    try {
        const response = await fetch("/api/ai-recipe", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ prompt })
        });

        const data = await response.json();

        if (data.error) {
            resultsDiv.innerHTML = "❌ " + data.error;
        } else {
            resultsDiv.innerHTML = `
                <h3>${data.title || "AI Recipe"}</h3>
                <p>${data.text}</p>
                ${data.image_url ? `<img src="${data.image_url}" alt="Recipe Image" style="max-width:400px; margin-top:10px;">` : ""}
            `;
        }
    } catch (err) {
        resultsDiv.innerHTML = "⚠️ Failed to generate recipe.";
        console.error(err);
    }
}
