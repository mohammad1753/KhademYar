(() => {
  const faDigits = "۰۱۲۳۴۵۶۷۸۹";
  const toLatin = (value) =>
    String(value).replace(/[۰-۹٠-٩]/g, (ch) =>
      String("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩".indexOf(ch) % 10),
    );
  const toPersian = (value) => String(value);
  const monthNames = [
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
  ];
  const weekdays = ["ش", "ی", "د", "س", "چ", "پ", "ج"];

  function j2g(jy, jm, jd) {
    jy += 1595;
    let days =
      -355668 +
      365 * jy +
      Math.floor(jy / 33) * 8 +
      Math.floor(((jy % 33) + 3) / 4) +
      jd +
      (jm - 1) * 31 -
      Math.floor(jm / 7) * (jm - 7);
    let gy = 400 * Math.floor(days / 146097);
    days %= 146097;
    if (days > 36524) {
      gy += 100 * Math.floor((days - 1) / 36524);
      days = (days - 1) % 36524;
      if (days >= 365) days++;
    }
    gy += 4 * Math.floor(days / 1461);
    days %= 1461;
    if (days > 365) {
      gy += Math.floor((days - 1) / 365);
      days = (days - 1) % 365;
    }
    let gd = days + 1;
    const leap = gy % 4 === 0 && (gy % 100 !== 0 || gy % 400 === 0);
    const lens = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    let gm = 1;
    for (const len of lens) {
      if (gd <= len) break;
      gd -= len;
      gm++;
    }
    return [gy, gm, gd];
  }
  function g2j(gy, gm, gd) {
    const gdm = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
    const gy2 = gm > 2 ? gy + 1 : gy;
    let days =
      355666 +
      365 * gy +
      Math.floor((gy2 + 3) / 4) -
      Math.floor((gy2 + 99) / 100) +
      Math.floor((gy2 + 399) / 400) +
      gd +
      gdm[gm - 1];
    let jy = -1595 + 33 * Math.floor(days / 12053);
    days %= 12053;
    jy += 4 * Math.floor(days / 1461);
    days %= 1461;
    if (days > 365) {
      jy += Math.floor((days - 1) / 365);
      days = (days - 1) % 365;
    }
    let jm, jd;
    if (days < 186) {
      jm = 1 + Math.floor(days / 31);
      jd = 1 + (days % 31);
    } else {
      jm = 7 + Math.floor((days - 186) / 30);
      jd = 1 + ((days - 186) % 30);
    }
    return [jy, jm, jd];
  }
  const monthLength = (year, month) => {
    const currentMonth = j2g(year, month, 1);

    const nextMonth =
      month === 12 ? j2g(year + 1, 1, 1) : j2g(year, month + 1, 1);

    const currentTimestamp = Date.UTC(...currentMonth);
    const nextTimestamp = Date.UTC(...nextMonth);

    return Math.round((nextTimestamp - currentTimestamp) / 86400000);
  };
  const fmt = (y, m, d) =>
    `${y}/${String(m).padStart(2, "0")}/${String(d).padStart(2, "0")}`;
  const today = g2j(
    new Date().getFullYear(),
    new Date().getMonth() + 1,
    new Date().getDate(),
  );

  document.querySelectorAll('[data-jalali-picker="true"]').forEach((input) => {
    const wrapper = document.createElement("div");
    wrapper.className = "jalali-picker";
    input.parentNode.insertBefore(wrapper, input);
    wrapper.appendChild(input);
    const panel = document.createElement("div");
    panel.className = "jalali-picker-panel";
    panel.hidden = true;
    wrapper.appendChild(panel);
    let viewYear = today[0],
      viewMonth = today[1];
    const readValue = () => {
      const p = toLatin(input.value)
        .replace(/[-.]/g, "/")
        .split("/")
        .map(Number);
      return p.length === 3 && p.every(Number.isFinite) ? p : null;
    };
    function draw() {
      panel.innerHTML = "";

      // Header
      const head = document.createElement("div");
      head.className = "jalali-picker-head";

      // Month selector
      const monthSelect = document.createElement("select");

      monthNames.forEach((name, index) => {
        const option = document.createElement("option");

        option.value = String(index + 1);
        option.textContent = name;

        monthSelect.appendChild(option);
      });

      monthSelect.value = String(viewMonth);

      // Year selector
      const yearSelect = document.createElement("select");

      for (let year = today[0] - 120; year <= today[0]; year++) {
        const option = document.createElement("option");

        option.value = String(year);
        option.textContent = toPersian(year);

        yearSelect.appendChild(option);
      }

      yearSelect.value = String(viewYear);

      monthSelect.addEventListener("change", () => {
        viewMonth = Number(monthSelect.value);
        draw();
      });

      yearSelect.addEventListener("change", () => {
        viewYear = Number(yearSelect.value);
        draw();
      });

      head.append(monthSelect, yearSelect);
      panel.appendChild(head);

      // Calendar grid
      const grid = document.createElement("div");
      grid.className = "jalali-picker-grid";

      weekdays.forEach((day) => {
        const element = document.createElement("span");

        element.className = "jalali-weekday";
        element.textContent = day;

        grid.appendChild(element);
      });

      const firstDay = j2g(viewYear, viewMonth, 1);

      const offset = (new Date(Date.UTC(...firstDay)).getUTCDay() + 1) % 7;

      for (let i = 0; i < offset; i++) {
        grid.appendChild(document.createElement("span"));
      }

      const selected = readValue();

      const totalDays = monthLength(viewYear, viewMonth);

      for (let day = 1; day <= totalDays; day++) {
        const button = document.createElement("button");

        button.type = "button";
        button.className = "jalali-day";
        button.textContent = toPersian(day);

        if (
          viewYear === today[0] &&
          viewMonth === today[1] &&
          day === today[2]
        ) {
          button.classList.add("is-today");
        }

        if (
          selected &&
          selected[0] === viewYear &&
          selected[1] === viewMonth &&
          selected[2] === day
        ) {
          button.classList.add("is-selected");
        }

        button.addEventListener("click", () => {
          input.value = toPersian(fmt(viewYear, viewMonth, day));

          input.dispatchEvent(new Event("input", { bubbles: true }));

          input.dispatchEvent(new Event("change", { bubbles: true }));

          panel.hidden = true;
        });

        grid.appendChild(button);
      }

      panel.appendChild(grid);

      // Footer
      const footer = document.createElement("div");
      footer.className = "jalali-picker-foot";

      const clearButton = document.createElement("button");
      clearButton.type = "button";
      clearButton.textContent = "پاک کردن";

      clearButton.addEventListener("click", () => {
        input.value = "";

        input.dispatchEvent(new Event("change", { bubbles: true }));

        panel.hidden = true;
      });

      const todayButton = document.createElement("button");
      todayButton.type = "button";
      todayButton.textContent = "امروز";

      todayButton.addEventListener("click", () => {
        viewYear = today[0];
        viewMonth = today[1];

        input.value = toPersian(fmt(...today));

        input.dispatchEvent(new Event("change", { bubbles: true }));

        panel.hidden = true;
      });

      footer.append(clearButton, todayButton);
      panel.appendChild(footer);
    }
    input.addEventListener("focus", () => {
      const v = readValue();
      if (v && v[1] >= 1 && v[1] <= 12) {
        viewYear = v[0];
        viewMonth = v[1];
      }
      draw();
      panel.hidden = false;
    });
    input.addEventListener("click", () => {
      if (panel.hidden) {
        draw();
        panel.hidden = false;
      }
    });
    document.addEventListener("click", (event) => {
      if (!wrapper.contains(event.target)) panel.hidden = true;
    });
    input.addEventListener("blur", () => {
      const v = readValue();
      if (
        v &&
        v.length === 3 &&
        v[1] >= 1 &&
        v[1] <= 12 &&
        v[2] >= 1 &&
        v[2] <= monthLength(v[0], v[1])
      )
        input.value = toPersian(fmt(...v));
    });
  });

  document
    .querySelectorAll('textarea[data-autogrow="true"]')
    .forEach((area) => {
      const resize = () => {
        area.style.height = "auto";
        area.style.height = `${Math.max(58, area.scrollHeight)}px`;
      };
      area.addEventListener("input", resize);
      resize();
    });
  const resumeInput = document.getElementById("resume-input");
  const fileName = document.getElementById("file-name");
  if (resumeInput && fileName)
    resumeInput.addEventListener("change", () => {
      fileName.textContent = resumeInput.files[0]
        ? `فایل انتخاب‌شده: ${resumeInput.files[0].name}`
        : "هنوز فایلی انتخاب نشده است";
    });
  document.querySelectorAll("[data-copy-target]").forEach((button) =>
    button.addEventListener("click", async () => {
      const target = document.getElementById(button.dataset.copyTarget);
      if (!target) return;
      try {
        await navigator.clipboard.writeText(target.textContent.trim());
        button.textContent = "کپی شد";
      } catch {
        button.textContent = "کد را انتخاب و کپی کنید";
      }
    }),
  );
})();


(() => {
  // Display selected upload names for the three document inputs.
  [
    ["birth-certificate-input", "birth-certificate-name"],
    ["national-card-input", "national-card-name"],
    ["resume-input", "resume-name"],
  ].forEach(([inputId, labelId]) => {
    const fileInput = document.getElementById(inputId);
    const fileLabel = document.getElementById(labelId);
    if (fileInput && fileLabel) {
      fileInput.addEventListener("change", () => {
        fileLabel.textContent = fileInput.files.length
          ? fileInput.files[0].name
          : "هنوز فایلی انتخاب نشده است";
      });
    }
  });

  // Show the sacrifice-history details only when the user selects "yes".
  const sacrificeSelect = document.querySelector('[data-sacrifice-toggle="true"]');
  const sacrificeDetails = document.querySelector('[data-sacrifice-details-wrapper]');
  if (sacrificeSelect && sacrificeDetails) {
    const detailsField = sacrificeDetails.querySelector('textarea, input');
    const updateSacrificeDetails = () => {
      const visible = sacrificeSelect.value === "yes";
      sacrificeDetails.hidden = !visible;
      if (detailsField) detailsField.required = visible;
    };
    sacrificeSelect.addEventListener("change", updateSacrificeDetails);
    updateSacrificeDetails();
  }
})();

(() => {
  const employmentSelect = document.querySelector('[data-employment-toggle="true"]');
  const jobTitleWrapper = document.querySelector("[data-job-title-wrapper]");
  if (employmentSelect && jobTitleWrapper) {
    const jobTitleInput = jobTitleWrapper.querySelector("input, textarea");
    const updateJobTitle = () => {
      const visible = employmentSelect.value === "employed";
      jobTitleWrapper.hidden = !visible;
      if (jobTitleInput) {
        jobTitleInput.required = visible;
        if (!visible) jobTitleInput.value = "";
      }
    };
    employmentSelect.addEventListener("change", updateJobTitle);
    updateJobTitle();
  }

  const provinceSelect = document.querySelector("[data-location-province]");
  const citySelect = document.querySelector("[data-location-city]");
  if (provinceSelect && citySelect) {
    let citiesPromise = null;
    let provincesPromise = null;
    const initialCity = citySelect.value;
    const loadProvinces = () => {
      if (!provincesPromise) {
        provincesPromise = fetch(provinceSelect.dataset.provincesUrl)
          .then((response) => {
            if (!response.ok) throw new Error("provinces file could not be loaded");
            return response.json();
          });
      }
      return provincesPromise;
    };
    const loadCities = () => {
      if (!citiesPromise) {
        citiesPromise = fetch(provinceSelect.dataset.citiesUrl)
          .then((response) => {
            if (!response.ok) throw new Error("cities file could not be loaded");
            return response.json();
          });
      }
      return citiesPromise;
    };

    const populateCities = async (selectedCity = "") => {
      const provinceOption = provinceSelect.options[provinceSelect.selectedIndex];
      const provinceName = provinceOption ? provinceOption.textContent.trim() : "";
      citySelect.innerHTML = "";
      citySelect.add(new Option("در حال بارگذاری شهرها...", ""));
      citySelect.disabled = true;

      if (!provinceSelect.value) {
        citySelect.innerHTML = "";
        citySelect.add(new Option("ابتدا استان را انتخاب کنید", ""));
        return;
      }

      try {
        const provinces = await loadProvinces();
        const found = provinces.find((item) => item.name === provinceName);
        const id = found ? String(found.id) : null;
        const cities = await loadCities();
        const filtered = cities
          .filter((city) => String(city.province_id) === id)
          .map((city) => city.name)
          .sort((a, b) => a.localeCompare(b, "fa"));
        citySelect.innerHTML = "";
        citySelect.add(new Option("شهر را انتخاب کنید", ""));
        filtered.forEach((name) => citySelect.add(new Option(name, name)));
        citySelect.disabled = false;
        if (selectedCity && filtered.includes(selectedCity)) {
          citySelect.value = selectedCity;
        }
      } catch (error) {
        citySelect.innerHTML = "";
        citySelect.add(new Option("بارگذاری شهرها ناموفق بود", ""));
        citySelect.disabled = true;
      }
    };

    provinceSelect.addEventListener("change", () => populateCities());
    citySelect.disabled = !provinceSelect.value;
    if (provinceSelect.value) populateCities(initialCity);
  }
})();
