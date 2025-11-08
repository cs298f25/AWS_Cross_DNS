function formatCellValue(value) {
    if (value === null || value === undefined || value === "") {
        return "—";
    }
    return value;
}

function populateSubdomainTable(data) {
    const tableBody = document.querySelector("#subdomain-table tbody");
    if (!tableBody) {
        return;
    }

    tableBody.innerHTML = "";

    data.forEach((entry) => {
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
        if (!entry.lastModifiedAt) {
            timestampCell.classList.add("empty");
        }
        row.appendChild(timestampCell);

        tableBody.appendChild(row);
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
            populateSubdomainTable(payload.data || []);
        })
        .catch((error) => {
            console.error("Failed to load subdomains:", error);
        });
}

window.addEventListener("DOMContentLoaded", loadSubdomains);
