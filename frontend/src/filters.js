
/*
 * Filter module
 * Filters service records by semester, date range, and unit.
 */

function getSelectedFilters() {
    return {
        semester: document.getElementById("semesterFilter").value,
        startDate: document.getElementById("startDateFilter").value,
        endDate: document.getElementById("endDateFilter").value,
        unit: document.getElementById("unitFilter").value
    };
}

function filterRecords(records, filters) {
    return records.filter(record => {
        // Change these property names if your app.js uses different names.
        const recordSemester = record.term;
        const recordDate = record.date;
        const recordUnit = record.unit;

        const matchesSemester =
            !filters.semester ||
            recordSemester === filters.semester;

        const matchesUnit =
            !filters.unit ||
            recordUnit === filters.unit;

        const matchesStartDate =
            !filters.startDate ||
            recordDate >= filters.startDate;

        const matchesEndDate =
            !filters.endDate ||
            recordDate <= filters.endDate;

        return (
            matchesSemester &&
            matchesUnit &&
            matchesStartDate &&
            matchesEndDate
        );
    });
}

function populateFilterOptions(records) {
    const semesterFilter = document.getElementById("semesterFilter");
    const unitFilter = document.getElementById("unitFilter");

    if (!semesterFilter || !unitFilter) return;

    const selectedSemester = semesterFilter.value;
    const selectedUnit = unitFilter.value;

    const semesters = [...new Set(
        records.map(record => record.term).filter(Boolean)
    )].sort();

    const units = [...new Set(
        records.map(record => record.unit).filter(Boolean)
    )].sort();

    semesterFilter.innerHTML =
        '<option value="">All semesters</option>';

    semesters.forEach(semester => {
        const option = document.createElement("option");
        option.value = semester;
        option.textContent = semester;
        semesterFilter.appendChild(option);
    });

    unitFilter.innerHTML =
        '<option value="">All units</option>';

    units.forEach(unit => {
        const option = document.createElement("option");
        option.value = unit;
        option.textContent = unit;
        unitFilter.appendChild(option);
    });

    if (semesters.includes(selectedSemester)) {
        semesterFilter.value = selectedSemester;
    }

    if (units.includes(selectedUnit)) {
        unitFilter.value = selectedUnit;
    }
}

function bindFilterEvents(recordsProvider, onFiltersChanged) {
    const filterIds = [
        "semesterFilter",
        "startDateFilter",
        "endDateFilter",
        "unitFilter"
    ];

    filterIds.forEach(id => {
        const element = document.getElementById(id);

        if (element) {
            element.addEventListener("change", () => {
                const records = recordsProvider();
                const filters = getSelectedFilters();
                const filteredRecords = filterRecords(records, filters);

                onFiltersChanged(filteredRecords);
            });
        }
    });

    const resetButton = document.getElementById("resetFiltersBtn");

    if (resetButton) {
        resetButton.addEventListener("click", () => {
            filterIds.forEach(id => {
                const element = document.getElementById(id);
                if (element) element.value = "";
            });

            const records = recordsProvider();
            onFiltersChanged(filterRecords(records, getSelectedFilters()));
        });
    }
}
