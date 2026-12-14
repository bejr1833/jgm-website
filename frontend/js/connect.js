
document.addEventListener("DOMContentLoaded", () => {

  // PRAYER REQUEST FORM
  const prayerForm = document.getElementById("prayer-form");
  const prayerMessage = document.getElementById("prayer-form-message");

  if (prayerForm && prayerMessage) {
    const button = prayerForm.querySelector('button[type="submit"]');

    prayerForm.addEventListener("submit", async (event) => {
      event.preventDefault();

      if (!prayerForm.checkValidity()) {
        prayerForm.reportValidity();
        return;
      }

      const data = new FormData(prayerForm);

      const requestData = {
        full_name: data.get("full_name").trim(),
        email: data.get("email").trim(),
        phone: data.get("phone").trim(),
        request_text: data.get("request_text").trim(),
        is_confidential: data.get("is_confidential") === "on"
      };

      button.disabled = true;
      button.textContent = "Submitting...";

      try {
        const response = await fetch(`${window.JGM_CONFIG.API_BASE_URL}/api/prayer-requests/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(requestData)
        });

        const result = await response.json();

        if (!response.ok) {
          throw new Error(JSON.stringify(result));
        }

        prayerMessage.textContent = result.message || "Prayer request received.";
        prayerMessage.className = "form-message is-success";
        prayerForm.reset();

      } catch (error) {
        console.error("Prayer error:", error);
        prayerMessage.textContent = "Unable to submit. Please try again.";
        prayerMessage.className = "form-message is-error";

      } finally {
        button.disabled = false;
        button.textContent = "Submit Prayer Request";
      }
    });
  }


  // ASK A QUESTION FORM
  const questionForm = document.getElementById("question-form");
  const questionMessage = document.getElementById("question-form-message");

  if (questionForm && questionMessage) {
    const button = questionForm.querySelector('button[type="submit"]');

    questionForm.addEventListener("submit", async (event) => {
      event.preventDefault();

      if (!questionForm.checkValidity()) {
        questionForm.reportValidity();
        return;
      }

      const data = new FormData(questionForm);

      const requestData = {
        name: data.get("full_name").trim(),
        email: data.get("email").trim(),
        message: data.get("message").trim()
      };

      button.disabled = true;
      button.textContent = "Sending...";

      try {
        const response = await fetch(`${window.JGM_CONFIG.API_BASE_URL}/api/questions/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(requestData)
        });

        const result = await response.json();

        if (!response.ok) {
          throw new Error(JSON.stringify(result));
        }

        questionMessage.textContent =
          result.message || "Your question has been received. Thank you!";

        questionMessage.className = "form-message is-success";
        questionForm.reset();

      } catch (error) {
        console.error("Question error:", error);
        questionMessage.textContent = "Unable to send your question. Please try again.";
        questionMessage.className = "form-message is-error";

      } finally {
        button.disabled = false;
        button.textContent = "Send Your Question";
      }
    });
  }

});
