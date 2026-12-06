// The admin: a small text editor (bold, headings, lists, links, pictures, PDFs), picture fields, "refill from the
// calendar", and confirmations. What the editor produces is cleaned again on the server.
(() => {
  "use strict";
  const { csrf, upload: uploadUrl, services: servicesUrl } = document.body.dataset;
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

  // Sends a picture or a PDF and returns how it is written in stored text; throws with the server's words when
  // it is refused.
  async function upload(file) {
    const body = new FormData();
    body.append("file", file);
    const response = await fetch(uploadUrl, { method: "POST", body, headers: { "X-CSRF": csrf } });
    const answer = await response.json();
    if (answer.error) throw new Error(answer.error);
    return answer.url;
  }

  // document.execCommand is old but is still what every browser gives a plain editing box.
  const run = (command, value = null) => document.execCommand(command, false, value);

  for (const editor of $$("[data-editor]")) {
    const area = editor.querySelector(".area");
    const field = document.querySelector(`textarea[name="${editor.dataset.editor}"]`);
    const sync = () => { field.value = area.innerHTML; };
    const insert = async file => {             // a picture goes in as itself, a PDF as a link named after it
      try {
        const url = await upload(file);
        area.focus();
        if (url.endsWith(".pdf")) {
          const link = Object.assign(document.createElement("a"), { href: url, textContent: file.name.replace(/\.pdf$/i, "") });
          run("insertHTML", link.outerHTML);
        } else {
          run("insertImage", url);
        }
        sync();
      } catch (error) {
        window.alert(error.message);
      }
    };
    const choose = accept => {
      const input = Object.assign(document.createElement("input"), { type: "file", accept });
      input.addEventListener("change", () => { if (input.files[0]) insert(input.files[0]); });
      input.click();
    };
    area.addEventListener("input", sync);
    editor.querySelector(".tools").addEventListener("click", event => {
      const button = event.target.closest("button");
      if (!button) return;
      area.focus();
      if (button.dataset.command) run(button.dataset.command);
      else if (button.dataset.block) run("formatBlock", button.dataset.block);
      else if ("link" in button.dataset) {
        const url = window.prompt("Link to (a web address, or for a phone: tel:+12395550100)", "https://");
        if (url) run("createLink", url);
      } else if ("picture" in button.dataset) choose("image/*");
      else if ("file" in button.dataset) choose("application/pdf");
      sync();
    });
    area.addEventListener("paste", event => {      // a pasted picture is uploaded like a chosen one
      const picture = [...event.clipboardData.items].find(item => item.type.startsWith("image/"));
      if (picture) {
        event.preventDefault();
        insert(picture.getAsFile());
      } else {
        setTimeout(sync);
      }
    });
  }

  for (const box of $$("[data-picture-field]")) {
    const value = box.querySelector("input[type=hidden]"), thumb = box.querySelector(".thumb");
    const file = box.querySelector("input[type=file]"), remove = box.querySelector("[data-remove]");
    const set = url => { value.value = url; thumb.src = url; thumb.hidden = remove.hidden = !url; };
    file.addEventListener("change", async () => {
      if (!file.files[0]) return;
      try { set(await upload(file.files[0])); } catch (error) { window.alert(error.message); }
    });
    remove.addEventListener("click", () => set(""));
  }

  // refill the week's services from the parish calendar
  for (const button of $$("[data-refill]")) {
    button.addEventListener("click", async () => {
      const area = document.querySelector(`[data-editor="${button.dataset.refill}"] .area`);
      if (area.textContent.trim() && !window.confirm("Replace what's there with the calendar's services?")) return;
      const date = document.querySelector("input[name=date]").value;
      const response = await fetch(`${servicesUrl}?date=${encodeURIComponent(date)}`);
      area.innerHTML = (await response.json()).html || "<p>The calendar has nothing that week.</p>";
      area.dispatchEvent(new Event("input"));
    });
  }

  // ask before deleting
  document.addEventListener("submit", event => {
    const question = event.submitter?.dataset.confirm;
    if (question && !window.confirm(question)) event.preventDefault();
  });
})();
