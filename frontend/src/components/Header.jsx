import { Link, NavLink, useNavigate } from "react-router-dom";
import { Search, Menu, X, Hammer, Lock, Phone } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../lib/api";

export default function Header() {
    const [open, setMobileOpen] = useState(false);
    const [q, setQ] = useState("");
    const [cats, setCats] = useState([]);
    const [settings, setSettings] = useState(null);
    const navigate = useNavigate();

    useEffect(() => {
        api.get("/categories").then((r) => setCats(r.data || [])).catch(() => {});
        api.get("/settings").then((r) => setSettings(r.data)).catch(() => {});
    }, []);

    const submit = (e) => {
        e.preventDefault();
        if (q.trim()) navigate(`/productos?q=${encodeURIComponent(q.trim())}`);
    };

    return (
        <header className="sticky top-0 z-40 bg-[#0f1419] text-white border-b border-white/10" data-testid="site-header">
            {/* top bar */}
            <div className="bg-[#f26522] text-[#0f1419]">
                <div className="max-w-7xl mx-auto px-4 py-1.5 flex items-center justify-between text-[11px] font-bold uppercase tracking-widest">
                    <span className="hidden sm:inline">{settings?.tagline || "Catálogo profesional para construcción"}</span>
                    <span className="sm:hidden">Ferretería Lozmar</span>
                    {settings?.phone && (
                        <span className="hidden md:inline-flex items-center gap-1"><Phone className="w-3 h-3" /> {settings.phone}</span>
                    )}
                </div>
            </div>
            <div className="max-w-7xl mx-auto px-4 h-16 flex items-center gap-4">
                <Link to="/" className="flex items-center gap-2" data-testid="nav-logo">
                    <span className="inline-flex items-center justify-center w-9 h-9 bg-[#f26522] text-[#0f1419]">
                        <Hammer className="w-5 h-5" strokeWidth={2.5} />
                    </span>
                    <div className="leading-none">
                        <div className="font-display text-xl font-bold uppercase tracking-tight">Ferretería</div>
                        <div className="font-display text-[11px] font-bold uppercase tracking-[0.4em] text-[#f26522]">Lozmar</div>
                    </div>
                </Link>

                <form onSubmit={submit} className="hidden md:flex flex-1 max-w-xl ml-6" data-testid="header-search-form">
                    <div className="flex w-full">
                        <input
                            value={q}
                            onChange={(e) => setQ(e.target.value)}
                            type="text"
                            placeholder="Buscar martillo, taladro, cemento…"
                            className="flex-1 px-4 py-2.5 bg-white text-[#0f1419] text-sm focus:outline-none border-2 border-white"
                            data-testid="header-search-input"
                        />
                        <button type="submit" className="px-5 bg-[#f26522] text-[#0f1419] border-2 border-[#f26522] hover:bg-white" data-testid="header-search-submit">
                            <Search className="w-4 h-4" />
                        </button>
                    </div>
                </form>

                <nav className="hidden lg:flex items-center gap-6 ml-auto text-sm font-bold uppercase tracking-wider">
                    <NavLink to="/" end className={({ isActive }) => `hover:text-[#f26522] ${isActive ? "text-[#f26522]" : ""}`} data-testid="nav-home">Inicio</NavLink>
                    <NavLink to="/productos" className={({ isActive }) => `hover:text-[#f26522] ${isActive ? "text-[#f26522]" : ""}`} data-testid="nav-products">Productos</NavLink>
                    <div className="relative group" data-testid="nav-cats">
                        <button className="hover:text-[#f26522]">Categorías</button>
                        <div className="absolute top-full right-0 mt-2 w-72 bg-[#0f1419] border border-white/15 invisible opacity-0 group-hover:visible group-hover:opacity-100 transition">
                            <div className="grid grid-cols-1 divide-y divide-white/10">
                                {cats.map((c) => (
                                    <Link
                                        key={c.id}
                                        to={`/categoria/${c.slug}`}
                                        className="px-4 py-2.5 text-xs hover:bg-[#f26522] hover:text-[#0f1419]"
                                        data-testid={`nav-cat-${c.slug}`}
                                    >
                                        {c.name}
                                    </Link>
                                ))}
                            </div>
                        </div>
                    </div>
                    <NavLink to="/contacto" className={({ isActive }) => `hover:text-[#f26522] ${isActive ? "text-[#f26522]" : ""}`} data-testid="nav-contact">Contacto</NavLink>
                </nav>

                <Link
                    to="/admin/login"
                    className="ml-auto lg:ml-4 inline-flex items-center gap-2 px-3 py-2 border-2 border-[#f26522] text-[#f26522] hover:bg-[#f26522] hover:text-[#0f1419]"
                    data-testid="header-admin-link"
                    title="Acceso administrador"
                >
                    <Lock className="w-4 h-4" />
                    <span className="text-xs font-bold uppercase tracking-wider hidden sm:inline">Admin</span>
                </Link>

                <button onClick={() => setMobileOpen((o) => !o)} className="lg:hidden p-2 border-2 border-white" aria-label="Menu" data-testid="mobile-menu-btn">
                    {open ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
                </button>
            </div>

            {open && (
                <div className="lg:hidden border-t border-white/10 bg-[#0f1419]">
                    <form onSubmit={submit} className="p-4">
                        <div className="flex">
                            <input
                                value={q}
                                onChange={(e) => setQ(e.target.value)}
                                type="text"
                                placeholder="Buscar..."
                                className="flex-1 px-4 py-2.5 bg-white text-[#0f1419] text-sm focus:outline-none border-2 border-white"
                                data-testid="mobile-search-input"
                            />
                            <button type="submit" className="px-4 bg-[#f26522] text-[#0f1419] border-2 border-[#f26522]">
                                <Search className="w-4 h-4" />
                            </button>
                        </div>
                    </form>
                    <div className="grid">
                        <NavLink onClick={() => setMobileOpen(false)} to="/" end className="px-4 py-3 border-t border-white/10 text-sm font-bold uppercase">Inicio</NavLink>
                        <NavLink onClick={() => setMobileOpen(false)} to="/productos" className="px-4 py-3 border-t border-white/10 text-sm font-bold uppercase">Productos</NavLink>
                        <NavLink onClick={() => setMobileOpen(false)} to="/contacto" className="px-4 py-3 border-t border-white/10 text-sm font-bold uppercase">Contacto</NavLink>
                        {cats.map((c) => (
                            <Link
                                key={c.id}
                                onClick={() => setMobileOpen(false)}
                                to={`/categoria/${c.slug}`}
                                className="px-4 py-3 border-t border-white/10 text-xs uppercase"
                            >
                                {c.name}
                            </Link>
                        ))}
                    </div>
                </div>
            )}
        </header>
    );
}
