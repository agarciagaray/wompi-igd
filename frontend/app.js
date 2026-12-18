const lookupForm = document.querySelector("#lookup-form");
const cedulaInput = document.querySelector("#cedula");
const lookupButton = document.querySelector("#lookup-button");
const lookupMessage = document.querySelector("#lookup-message");
const creditControls = document.querySelector("#credit-controls");
const creditSelect = document.querySelector("#credit-select");
const summary = document.querySelector("#summary");
const installmentAmount = document.querySelector("#installment-amount");
const totalAmount = document.querySelector("#total-amount");
const paymentType = document.querySelector("#payment-type");
const payButton = document.querySelector("#pay-button");
const returnPanel = document.querySelector("#return-panel");
const returnMessage = document.querySelector("#return-message");
const refreshStatusButton = document.querySelector("#refresh-status");
let currentCredits = [];
let currentReference = "";

const money = (value) => new Intl.NumberFormat("es-CO", {
  style: "currency",
  currency: "COP",
  maximumFractionDigits: 0,
}).format(Number(value));

function showMessage(element, message, isError = false) {
  element.textContent = message;
  element.classList.toggle("error", isError);
}

async function apiRequest(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || "No fue posible completar la solicitud.");
  }
  return data;
}

function selectedCredit() {
  return currentCredits.find((credit) => credit.numero_credito === creditSelect.value);
}

function updateSummary() {
  const credit = selectedCredit();
  if (!credit) {
    summary.classList.add("hidden");
    return;
  }
  installmentAmount.textContent = money(credit.cuota_pendiente);
  totalAmount.textContent = money(credit.saldo_total);
  summary.classList.remove("hidden");
}

lookupForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const cedula = cedulaInput.value.trim();
  lookupButton.disabled = true;
  creditControls.classList.add("hidden");
  summary.classList.add("hidden");
  showMessage(lookupMessage, "Consultando la cartera...");
  try {
    const result = await apiRequest(`/api/v1/clientes/${encodeURIComponent(cedula)}/creditos`);
    currentCredits = result.creditos;
    if (currentCredits.length === 0) {
      showMessage(lookupMessage, "No se encontraron creditos para esta cedula.");
      return;
    }
    creditSelect.replaceChildren(...currentCredits.map((credit) => {
      const option = new Option(
        `Credito ${credit.numero_credito}`,
        credit.numero_credito,
      );
      return option;
    }));
    creditControls.classList.remove("hidden");
    showMessage(lookupMessage, `${currentCredits.length} credito(s) encontrado(s).`);
    updateSummary();
  } catch (error) {
    showMessage(lookupMessage, error.message, true);
  } finally {
    lookupButton.disabled = false;
  }
});

creditSelect.addEventListener("change", updateSummary);

payButton.addEventListener("click", async () => {
  const credit = selectedCredit();
  if (!credit) return;
  payButton.disabled = true;
  showMessage(lookupMessage, "Creando un intento de pago...");
  try {
    const payment = await apiRequest(
      `/api/v1/creditos/${encodeURIComponent(credit.numero_credito)}/pagos`,
      {
        method: "POST",
        body: JSON.stringify({
          cedula: cedulaInput.value.trim(),
          tipo_pago: paymentType.value,
        }),
      },
    );
    const checkout = new URL(payment.checkout_url);
    if (checkout.origin !== "https://checkout.wompi.co" || checkout.pathname !== "/p/") {
      throw new Error("La URL de Checkout recibida no es valida.");
    }
    window.location.assign(checkout.href);
  } catch (error) {
    showMessage(lookupMessage, error.message, true);
    payButton.disabled = false;
  }
});

async function refreshPaymentStatus() {
  if (!currentReference) return;
  refreshStatusButton.disabled = true;
  try {
    const payment = await apiRequest(`/api/v1/pagos/${encodeURIComponent(currentReference)}`);
    const statusText = payment.status === "APPROVED"
      ? "El webhook firmado confirmo el pago."
      : `Estado registrado: ${payment.status}. Si sigue pendiente, vuelve a consultar mas tarde.`;
    returnMessage.textContent = `${statusText} Referencia: ${payment.reference}.`;
  } catch (error) {
    returnMessage.textContent = error.message;
  } finally {
    refreshStatusButton.disabled = false;
  }
}

refreshStatusButton.addEventListener("click", refreshPaymentStatus);

const referenceFromReturn = new URLSearchParams(window.location.search).get("reference");
if (referenceFromReturn) {
  currentReference = referenceFromReturn;
  returnPanel.classList.remove("hidden");
  lookupForm.closest(".panel").classList.add("hidden");
}
