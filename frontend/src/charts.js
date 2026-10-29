
/*
 * Chart module
 * Draws simple HTML/CSS bar charts from filtered records.
 *
 * Expected record properties:
 * record.studentKey
 * record.unit
 * record.activityType
 */

function countUniqueStudentsBy(records, categoryField) {
    const categoryStudents = new Map();

    records.forEach(record => {
        const studentKey = record.studentKey;
        const category = record[categoryField];

        if (!studentKey || !category) return;

        if (!categoryStudents.has(category)) {
            categoryStudents.set(category, new Set());
        }

        categoryStudents.get(category).add(studentKey);
    });

    const results = [];

    categoryStudents.forEach((studentKeys, category) => {
        results.push({
            category: category,
            count: studentKeys.size
        });
    });

    return results.sort((a, b) => b.count - a.count);
}

function drawBarChart(containerId, data) {
    const container = document.getElementById(containerId);

    if (!container) return;

    container.replaceChildren();

    if (data.length === 0) {
        const message = document.createElement("p");
        message.textContent = "No data available.";
        container.appendChild(message);
        return;
    }

    const maximum = Math.max(...data.map(item => item.count), 1);

    data.forEach(item => {
        const row = document.createElement("div");
        row.className = "bar-row";

        const label = document.createElement("span");
        label.className = "bar-label";
        label.textContent = item.category;

        const track = document.createElement("div");
        track.className = "bar-track";

        const bar = document.createElement("div");
        bar.className = "bar-fill";
        bar.style.width = `${(item.count / maximum) * 100}%`;

        const value = document.createElement("span");
        value.className = "bar-value";
        value.textContent = String(item.count);

        track.appendChild(bar);
        row.appendChild(label);
        row.appendChild(track);
        row.appendChild(value);

        container.appendChild(row);
    });
}

function renderCharts(filteredRecords) {
    const emptyMessage = document.getElementById("chartsEmptyMessage");

    if (emptyMessage) {
        emptyMessage.hidden = filteredRecords.length > 0;
    }

    const studentsByUnit = countUniqueStudentsBy(
        filteredRecords,
        "unit"
    );

    const studentsByActivity = countUniqueStudentsBy(
        filteredRecords,
        "activityType"
    );

    drawBarChart("studentsByUnitChart", studentsByUnit);
    drawBarChart("studentsByActivityChart", studentsByActivity);
}
