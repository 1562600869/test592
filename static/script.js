const API_BASE = '/api/plants';

const plantEmojis = ['🌱', '🌿', '☘️', '🍀', '🌵', '🎋', '🌴', '🌳', '🌲', '🌺', '🌸', '🌼', '🌻', '🌹', '🌷', '🪴'];

function getRandomEmoji() {
    return plantEmojis[Math.floor(Math.random() * plantEmojis.length)];
}

function formatDate(dateStr) {
    const d = new Date(dateStr);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function getTodayStr() {
    return formatDate(new Date());
}

async function loadPlants() {
    const res = await fetch(API_BASE);
    const data = await res.json();
    renderPlants(data.plants);
}

function renderPlants(plants) {
    const container = document.getElementById('plants');
    const emptyEl = document.getElementById('empty');
    const countEl = document.getElementById('count');

    countEl.textContent = plants.length;

    if (plants.length === 0) {
        container.innerHTML = '';
        emptyEl.classList.remove('hidden');
        return;
    }

    emptyEl.classList.add('hidden');
    container.innerHTML = plants.map(plant => createPlantCard(plant)).join('');

    container.querySelectorAll('.btn-water').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const id = e.target.dataset.id;
            waterPlant(id);
        });
    });

    container.querySelectorAll('.btn-delete').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const id = e.target.dataset.id;
            deletePlant(id);
        });
    });
}

function createPlantCard(plant) {
    const needsWater = plant.needs_water;
    const nextIn = plant.days_until_next;

    let statusText, statusClass;
    if (needsWater) {
        if (nextIn < 0) {
            statusText = `已逾期 ${-nextIn} 天`;
        } else {
            statusText = '今天需要浇水';
        }
        statusClass = 'status-urgent';
    } else {
        statusText = `还有 ${nextIn} 天`;
        statusClass = 'status-ok';
    }

    return `
        <div class="plant-card ${needsWater ? 'needs-water' : ''}" data-id="${plant.id}">
            <div class="plant-emoji">${getRandomEmoji()}</div>
            <div class="plant-info">
                <div class="plant-name">${escapeHtml(plant.name)}</div>
                ${plant.notes ? `<div class="plant-notes">${escapeHtml(plant.notes)}</div>` : ''}
                <div class="plant-meta">
                    <span>周期: <strong>${plant.cycle_days} 天</strong></span>
                    <span>上次浇水: <strong>${formatDate(plant.last_watered)}</strong></span>
                    <span>已浇水: <strong>${plant.days_since_watered} 天</strong></span>
                    <span class="status-badge ${statusClass}">${statusText}</span>
                </div>
            </div>
            <div class="plant-actions">
                <button class="btn-water" data-id="${plant.id}">💧 已浇水</button>
                <button class="btn-delete" data-id="${plant.id}">删除</button>
            </div>
        </div>
    `;
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

async function addPlant(e) {
    e.preventDefault();

    const name = document.getElementById('name').value.trim();
    const cycle = parseInt(document.getElementById('cycle').value);
    const lastWatered = document.getElementById('last_watered').value;
    const notes = document.getElementById('notes').value.trim();

    if (!name || cycle <= 0) {
        alert('请填写正确的信息');
        return;
    }

    const res = await fetch(API_BASE, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            name,
            cycle_days: cycle,
            last_watered: lastWatered,
            notes
        })
    });

    if (res.ok) {
        e.target.reset();
        document.getElementById('last_watered').value = getTodayStr();
        loadPlants();
    } else {
        const data = await res.json();
        alert('添加失败: ' + data.error);
    }
}

async function waterPlant(id) {
    const res = await fetch(`${API_BASE}/${id}/water`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    });

    if (res.ok) {
        loadPlants();
    }
}

async function deletePlant(id) {
    if (!confirm('确定要删除这株植物吗？')) {
        return;
    }

    const res = await fetch(`${API_BASE}/${id}`, {
        method: 'DELETE'
    });

    if (res.ok) {
        loadPlants();
    }
}

document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('last_watered').value = getTodayStr();
    document.getElementById('plant-form').addEventListener('submit', addPlant);
    loadPlants();
});
