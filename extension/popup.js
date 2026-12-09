document.addEventListener("DOMContentLoaded", () => {
  const shipment = document.getElementById("shipment");
  const details = document.getElementById("details");
  const invoiceWeight = document.getElementById("invoiceWeight");
  const packingWeight = document.getElementById("packingWeight");
  const missingDocs = document.getElementById("missingDocs");

  const capture = document.getElementById("capture");
  const send = document.getElementById("send");
  const analyze = document.getElementById("analyze");

  const status = document.getElementById("status");
  const aiResult = document.getElementById("aiResult");

  // CAPTURE PAGE TEXT
  capture.addEventListener("click", async () => {
    try {
      const [tab] = await chrome.tabs.query({
        active: true,
        currentWindow: true,
      });

      const result = await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        func: () => window.getSelection().toString(),
      });

      details.value = result[0].result || "";
      status.innerText = "Page text captured!";
    } catch (error) {
      status.innerText = "Capture Error: " + error.message;
    }
  });

  // SEND TO BACKEND
  send.addEventListener("click", async () => {
    if (!shipment.value.trim() || !details.value.trim()) {
      status.innerText = "Enter shipment ID and details";
      return;
    }

    try {
      status.innerText = "Sending...";

      const response = await fetch("http://127.0.0.1:8000/extension/capture", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          shipment_id: shipment.value.trim(),
          details: details.value.trim(),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Send failed");
      }

      status.innerText = "Successfully sent to CargoPilot!";
    } catch (error) {
      status.innerText = "Error: " + error.message;
    }
  });

  // FOUR AI AGENTS
  analyze.addEventListener("click", async () => {
    if (!shipment.value.trim() || !details.value.trim()) {
      status.innerText = "Enter shipment ID and document information";
      return;
    }

    try {
      status.innerText = "AI Agents are analyzing...";
      aiResult.textContent = "";

      const invoiceValue = invoiceWeight.value.trim();
      const packingValue = packingWeight.value.trim();

      const response = await fetch("http://127.0.0.1:8000/ai/analyze", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          shipment_id: shipment.value.trim(),

          document_text: details.value.trim(),

          invoice: {
            weight_kg: invoiceValue === "" ? null : Number(invoiceValue),
          },

          packing_list: {
            weight_kg: packingValue === "" ? null : Number(packingValue),
          },

          missing_documents: missingDocs.value
            .split(",")
            .map((x) => x.trim())
            .filter(Boolean),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "AI analysis failed");
      }

      aiResult.textContent = JSON.stringify(data.ai_analysis, null, 2);

      status.innerText = "AI Analysis Completed!";
    } catch (error) {
      status.innerText = "AI Error: " + error.message;
    }
  });
});
