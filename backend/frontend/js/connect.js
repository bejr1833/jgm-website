
document.addEventListener("DOMContentLoaded", () => {

  // ==========================================
  // 1. PRAYER REQUEST FORM
  // ==========================================

  const prayerForm = document.getElementById("prayer-form");
  const prayerMessage = document.getElementById("prayer-form-message");

  if (prayerForm && prayerMessage) {

    const prayerButton = prayerForm.querySelector('button[type="submit"]');

    prayerForm.addEventListener("submit", async (event) => {
      event.preventDefault();

      prayerMessage.textContent = "";
      prayerMessage.className = "form-message";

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

      prayerButton.disabled = true;
      prayerButton.textContent = "Submitting...";

      try {
        const response = await fetch(
          "http://127.0.0.1:8000/api/prayer-requests/",
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify(requestData)
          }
        );

        const result = await response.json();

        if (!response.ok) {
          throw new Error(
            result.message || "Unable to submit prayer request."
          );
        }

        prayerMessage.textContent =
          result.message || "Your prayer request has been received.";

        prayerMessage.classList.add("is-success");
        prayerForm.reset();

      } catch (error) {
        console.error("Prayer request error:", error);

        prayerMessage.textContent = error.message;
        prayerMessage.classList.add("is-error");

      } finally {
        prayerButton.disabled = false;
        prayerButton.textContent = "Submit Prayer Request";
      }
    });
  }


  // ==========================================
  // 2. ASK A QUESTION FORM
  // ==========================================

  const questionForm = document.getElementById("question-form");
  const questionMessage = document.getElementById("question-form-message");

  if (questionForm && questionMessage) {

    const questionButton = questionForm.querySelector('button[type="submit"]');

    questionForm.addEventListener("submit", async (event) => {
      event.preventDefault();

      questionMessage.textContent = "";
      questionMessage.className = "form-message";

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

      questionButton.disabled = true;
      questionButton.textContent = "Sending...";

      try {
        const response = await fetch(
          "http://127.0.0.1:8000/api/questions/",
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify(requestData)
          }
        );

        const result = await response.json();

        if (!response.ok) {
          throw new Error(
            result.message || "Unable to send your question."
          );
        }

        questionMessage.textContent =
          result.message || "Your question has been received. Thank you!";

        questionMessage.classList.add("is-success");
        questionForm.reset();

      } catch (error) {
        console.error("Question submission error:", error);

        questionMessage.textContent =
          error.message || "Unable to connect. Please try again.";

        questionMessage.classList.add("is-error");

      } finally {
        questionButton.disabled = false;
        questionButton.textContent = "Send Your Question";
      }
    });
  }

});
