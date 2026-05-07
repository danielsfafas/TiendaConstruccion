import { useEffect, useState } from "react";
import { api, formatApiErrorDetail } from "../lib/api";
import { Save, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";

export default function AdminSettings() {
    const [form, setForm] = useState(null);
    const [busy, setBusy] = useState(false);

    useEffect(() => {
        api.get("/settings").then((r) => {
            const rawHours = r.data?.hours?.length ? r.data.hours : [{ day: "Lunes a Viernes", time: "8:00 – 19:00" }];
            setForm({
                business_name: r.data?.business_name || "",
                tagline: r.data?.tagline || "",
                phone: r.data?.phone || "",
                whatsapp: r.data?.whatsapp || "",
                email: r.data?.email || "",
                address: r.data?.address || "",
                city: r.data?.city || "",
                map_url: r.data?.map_url || "",
                facebook: r.data?.facebook || "",
                instagram: r.data?.instagram || "",
                about: r.data?.about || "",
                hours: rawHours.map((h) => ({ ...h, _key: crypto.randomUUID() })),
            });
        });
    }, []);

    if (!form) return <div className="p-10 font-mono text-sm">Cargando…</div>;

    const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
    const setHour = (i, key, v) => setForm((f) => {
        const next = [...f.hours];
        next[i] = { ...next[i], [key]: v };
        return { ...f, hours: next };
    });
    const addHour = () => setForm((f) => ({ ...f, hours: [...f.hours, { day: "", time: "", _key: crypto.randomUUID() }] }));
    const removeHour = (i) => setForm((f) => ({ ...f, hours: f.hours.filter((_, idx) => idx !== i) }));

    const submit = async (e) => {
        e.preventDefault();
        setBusy(true);
        try {
            const payload = {
                ...form,
                hours: form.hours.map(({ _key, ...rest }) => rest), // strip client-only key
            };
            await api.put("/settings", payload);
            toast.success("Configuración guardada");
        } catch (e2) {
            toast.error(formatApiErrorDetail(e2.response?.data?.detail));
        } finally {
            setBusy(false);
        }
    };

    return (
        <div className="p-6 md:p-10" data-testid="admin-settings-page">
            <div className="border-b-2 border-[#0f1419] pb-4 mb-6">
                <span className="lz-section-label">Sitio</span>
                <h1 className="font-display text-4xl font-bold uppercase">Configuración</h1>
                <p className="text-sm text-[#0f1419]/60 mt-1">Datos de contacto, horarios e información del negocio.</p>
            </div>

            <form onSubmit={submit} className="grid lg:grid-cols-2 gap-6">
                <section className="border-2 border-[#0f1419] bg-white p-6 space-y-4">
                    <div className="text-xs font-bold uppercase tracking-[0.3em] text-[#f26522]">Negocio</div>
                    <Field label="Nombre del negocio" value={form.business_name} onChange={(v) => set("business_name", v)} testid="cfg-name" />
                    <Field label="Eslogan / Tagline" value={form.tagline} onChange={(v) => set("tagline", v)} testid="cfg-tagline" />
                    <div>
                        <label className="text-xs font-bold uppercase tracking-widest mb-1 block">Acerca de</label>
                        <textarea value={form.about} onChange={(e) => set("about", e.target.value)} className="lz-input min-h-[100px]" data-testid="cfg-about" />
                    </div>
                </section>

                <section className="border-2 border-[#0f1419] bg-white p-6 space-y-4">
                    <div className="text-xs font-bold uppercase tracking-[0.3em] text-[#f26522]">Contacto</div>
                    <Field label="Teléfono" value={form.phone} onChange={(v) => set("phone", v)} testid="cfg-phone" />
                    <Field label="WhatsApp (con lada, sin +)" value={form.whatsapp} onChange={(v) => set("whatsapp", v)} placeholder="525512345678" testid="cfg-whatsapp" />
                    <Field label="Email" type="email" value={form.email} onChange={(v) => set("email", v)} testid="cfg-email" />
                </section>

                <section className="border-2 border-[#0f1419] bg-white p-6 space-y-4">
                    <div className="text-xs font-bold uppercase tracking-[0.3em] text-[#f26522]">Ubicación</div>
                    <Field label="Dirección" value={form.address} onChange={(v) => set("address", v)} testid="cfg-address" />
                    <Field label="Ciudad / Estado" value={form.city} onChange={(v) => set("city", v)} testid="cfg-city" />
                    <Field label="URL de Google Maps" value={form.map_url} onChange={(v) => set("map_url", v)} testid="cfg-map" />
                </section>

                <section className="border-2 border-[#0f1419] bg-white p-6 space-y-4">
                    <div className="text-xs font-bold uppercase tracking-[0.3em] text-[#f26522]">Redes sociales</div>
                    <Field label="Facebook (URL)" value={form.facebook} onChange={(v) => set("facebook", v)} testid="cfg-fb" />
                    <Field label="Instagram (URL)" value={form.instagram} onChange={(v) => set("instagram", v)} testid="cfg-ig" />
                </section>

                <section className="border-2 border-[#0f1419] bg-white p-6 space-y-3 lg:col-span-2">
                    <div className="flex items-center justify-between">
                        <div className="text-xs font-bold uppercase tracking-[0.3em] text-[#f26522]">Horarios de atención</div>
                        <button type="button" onClick={addHour} className="lz-btn lz-btn-outline !py-1.5 !px-3 text-xs" data-testid="add-hour"><Plus className="w-3 h-3" /> Añadir</button>
                    </div>
                    <div className="space-y-2">
                        {form.hours.map((h, i) => (
                            <div key={h._key} className="grid grid-cols-12 gap-2" data-testid={`hour-row-${i}`}>
                                <input value={h.day} onChange={(e) => setHour(i, "day", e.target.value)} placeholder="Día (ej. Lunes a Viernes)" className="lz-input col-span-5" data-testid={`hour-day-${i}`} />
                                <input value={h.time} onChange={(e) => setHour(i, "time", e.target.value)} placeholder="Horario (ej. 8:00 – 19:00)" className="lz-input col-span-6" data-testid={`hour-time-${i}`} />
                                <button type="button" onClick={() => removeHour(i)} className="col-span-1 border-2 border-[#0f1419] hover:bg-red-600 hover:text-white" data-testid={`hour-del-${i}`}>
                                    <Trash2 className="w-3 h-3 mx-auto" />
                                </button>
                            </div>
                        ))}
                        {form.hours.length === 0 && <div className="text-xs text-[#0f1419]/60">Sin horarios. Añade el primero.</div>}
                    </div>
                </section>

                <div className="lg:col-span-2 flex justify-end">
                    <button type="submit" disabled={busy} className="lz-btn lz-btn-primary" data-testid="cfg-save">
                        <Save className="w-4 h-4" /> {busy ? "Guardando…" : "Guardar configuración"}
                    </button>
                </div>
            </form>
        </div>
    );
}

function Field({ label, value, onChange, type = "text", placeholder, testid }) {
    return (
        <div>
            <label className="text-xs font-bold uppercase tracking-widest mb-1 block">{label}</label>
            <input type={type} value={value || ""} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} className="lz-input" data-testid={testid} />
        </div>
    );
}
