const BASE_URL = "http://127.0.0.1:5000";

function approve(action) {
    const shipmentData = JSON.parse(localStorage.getItem("lastShipment"));

    fetch(BASE_URL + "/approve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            shipment_id: "SHIP-" + Date.now(),
            action: action,
            user: "admin",
            shipment_data: shipmentData
        })
    })
    .then(res => res.json())
    .then(data => {
        document.getElementById("result").innerText =
            JSON.stringify(data, null, 2);
    });
}