  // Ask a Question Form
  const questionForm = document.getElementById("question-form");

  if (questionForm) {
    questionForm.addEventListener("submit", async (event) => {
      event.preventDefault();

      if (!questionForm.checkValidity()) {
        questionForm.reportValidity();
        return;
      }

      const formData = new FormData(questionForm);

      const questionData = {
        name: formData.get("name").trim(),
        email: formData.get("email").trim(),
        message: formData.get("message").trim(),
      };

      const submitButton = questionForm.querySelector(
        'button[type="submit"]'
      );

      submitButton.disabled = true;
      submitButton.textContent = "Submitting...";

      try {
        const response = await fetch(
          "http://127.0.0.1:8000/api/questions/",
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify(questionData),
          }
        );

        const result = await response.json();

        if (!response.ok) {
          const errors = result.errors
            ? Object.values(result.errors).flat().join(" ")
            : "Unable to submit your question.";

          throw new Error(errors);
        }

        alert(result.message);
        questionForm.reset();

      } catch (error) {
        console.error("Question submission error:", error);
        alert(error.message || "Unable to connect. Please try again.");

      } finally {
        submitButton.disabled = false;
        submitButton.textContent = "Submit Question";
      }
    });
  }