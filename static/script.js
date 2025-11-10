function formatCellValue(value) {
    if (value === null || value === undefined || value === "") {
        return "—";
    }
    return value;
}

function createStudentSection(studentId, assignments) {
    const container = document.createElement("section");
    container.classList.add("student-section");

    const heading = document.createElement("h2");
    heading.textContent = studentId;
    container.appendChild(heading);

    if (!assignments || assignments.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.classList.add("empty-message");
        emptyMessage.textContent = "No subdomains registered.";
        container.appendChild(emptyMessage);
        return container;
    }

    const table = document.createElement("table");
    table.classList.add("subdomain-table");

    const thead = document.createElement("thead");
    thead.innerHTML = `
        <tr>
            <th>Subdomain</th>
            <th>IP Address</th>
            <th>Last Modified</th>
        </tr>`;
    table.appendChild(thead);

    const tbody = document.createElement("tbody");
    assignments.forEach((entry) => {
        const row = document.createElement("tr");

        const subdomainCell = document.createElement("td");
        subdomainCell.textContent = formatCellValue(entry.subdomain);
        row.appendChild(subdomainCell);

        const ipCell = document.createElement("td");
        ipCell.textContent = formatCellValue(entry.ipAddress);
        if (!entry.ipAddress) {
            ipCell.classList.add("empty");
        }
        row.appendChild(ipCell);

        const timestampCell = document.createElement("td");
        timestampCell.textContent = formatCellValue(entry.lastModifiedAt);
        row.appendChild(timestampCell);

        tbody.appendChild(row);
    });

    table.appendChild(tbody);
    container.appendChild(table);
    return container;
}

function renderStudentSubdomains(data) {
    const container = document.getElementById("student-subdomains");
    if (!container) {
        return;
    }

    container.innerHTML = "";

    const studentIds = Object.keys(data).sort();
    studentIds.forEach((studentId) => {
        const section = createStudentSection(studentId, data[studentId]);
        container.appendChild(section);
    });
}

function loadSubdomains() {
    fetch("/subdomains")
        .then((response) => {
            if (!response.ok) {
                throw new Error(`Request failed with status ${response.status}`);
            }
            return response.json();
        })
        .then((payload) => {
            renderStudentSubdomains(payload.data || {});
        })
        .catch((error) => {
            console.error("Failed to load subdomains:", error);
        });
}

window.addEventListener("DOMContentLoaded", loadSubdomains);
