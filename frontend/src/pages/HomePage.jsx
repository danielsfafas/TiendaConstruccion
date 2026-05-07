import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Wrench, ShieldCheck, Truck, Award } from "lucide-react";
import { api } from "../lib/api";
import ProductCard from "../components/ProductCard";

export default function HomePage() {
    const [featured, setFeatured] = useState([]);
    const [cats, setCats] = useState([]);
    const navigate = useNavigate();

    useEffect(() => {
        api.get("/products", { params: { featured: true, limit: 8 } })
            .then((r) => setFeatured(r.data.items || []))
            .catch(() => {});
        api.get("/categories").then((r) => setCats(r.data || [])).catch(() => {});
    }, []);

    return (
        <div data-testid="home-page">
            {/* HERO */}
            <section className="hero-blueprint text-white">
                <div className="max-w-7xl mx-auto px-4 py-20 md:py-28 grid md:grid-cols-12 gap-10 items-center relative">
                    <div className="md:col-span-7 fade-up">
                        <div className="inline-flex items-center gap-3 mb-6">
                            <span className="h-px w-10 bg-[#f26522]" />
                            <span className="text-xs font-bold uppercase tracking-[0.4em] text-[#f26522]">Desde 1992</span>
                        </div>
                        <h1 className="font-display text-5xl sm:text-6xl lg:text-7xl font-bold uppercase leading-[0.95] tracking-tight">
                            Construye<br />
                            con <span className="text-[#f26522]">poder</span>.<br />
                            Sin compromiso.
                        </h1>
                        <p className="mt-6 max-w-xl text-white/70 text-base md:text-lg">
                            Herramientas, materiales y equipo profesional de las mejores marcas. Todo lo que tu obra necesita en un solo lugar.
                        </p>
                        <div className="mt-8 flex flex-wrap gap-3">
                            <Link to="/productos" className="lz-btn lz-btn-primary" data-testid="hero-cta-shop">
                                Ver Catálogo <ArrowRight className="w-4 h-4" />
                            </Link>
                            <Link to="/productos?featured=1" className="lz-btn border-2 border-white text-white hover:bg-white hover:text-[#0f1419]" data-testid="hero-cta-featured">
                                Destacados
                            </Link>
                        </div>
                        <div className="mt-12 grid grid-cols-2 sm:grid-cols-4 gap-6 text-white/80">
                            <Stat n="32+" label="Años de experiencia" />
                            <Stat n="5,000+" label="Productos en stock" />
                            <Stat n="120+" label="Marcas disponibles" />
                            <Stat n="48h" label="Envío nacional" />
                        </div>
                    </div>
                    <div className="md:col-span-5 relative">
                        <div className="aspect-square border-2 border-[#f26522] relative">
                            <img
                                src="https://static.prod-images.emergentagent.com/jobs/29a5b8f3-d19d-49ef-b87c-dbb3b6bf2cd6/images/12ad44a63e06dc146dea958780ef6bd93423b3c6e17d76cc7fbbcc5861849e2f.png"
                                alt="Trabajador de construcción"
                                className="absolute inset-0 w-full h-full object-cover"
                            />
                            <div className="absolute -bottom-4 -right-4 bg-[#f26522] text-[#0f1419] p-4 max-w-[220px]">
                                <div className="text-[10px] font-bold uppercase tracking-[0.3em]">Marca destacada</div>
                                <div className="font-display text-2xl font-bold uppercase">Truper · DeWalt</div>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            {/* MARQUEE */}
            <section className="bg-[#f26522] text-[#0f1419] py-3 overflow-hidden border-y-2 border-[#0f1419]">
                <div className="marquee font-display font-bold uppercase tracking-widest text-sm">
                    {Array.from({ length: 2 }).map((_, k) => (
                        <div key={k} className="flex gap-12 px-6">
                            <span>★ Truper</span><span>★ DeWalt</span><span>★ Comex</span><span>★ CEMEX</span>
                            <span>★ Foset</span><span>★ Bticino</span><span>★ Condumex</span><span>★ Deacero</span>
                            <span>★ Cresco</span><span>★ Truper</span><span>★ DeWalt</span><span>★ Comex</span>
                        </div>
                    ))}
                </div>
            </section>

            {/* VALUE PROPS */}
            <section className="max-w-7xl mx-auto px-4 py-16 grid sm:grid-cols-2 lg:grid-cols-4 gap-0 border border-[#0f1419]">
                {[
                    { i: <Truck className="w-7 h-7" />, t: "Envío 48h", d: "Nacional a toda la república mexicana" },
                    { i: <ShieldCheck className="w-7 h-7" />, t: "Garantía total", d: "Productos originales con garantía de fábrica" },
                    { i: <Wrench className="w-7 h-7" />, t: "Asesoría técnica", d: "Expertos para resolver tu proyecto" },
                    { i: <Award className="w-7 h-7" />, t: "Mejores precios", d: "Precios competitivos para profesionales" },
                ].map((v, idx, arr) => (
                    <div key={v.t} className={`p-6 ${idx < arr.length - 1 ? "border-b sm:border-b lg:border-b-0 lg:border-r border-[#0f1419]/20" : ""}`}>
                        <div className="text-[#f26522] mb-3">{v.i}</div>
                        <div className="font-display text-xl font-bold uppercase">{v.t}</div>
                        <div className="text-sm text-[#0f1419]/70 mt-1">{v.d}</div>
                    </div>
                ))}
            </section>

            {/* CATEGORIES */}
            <section className="max-w-7xl mx-auto px-4 py-16">
                <div className="flex items-end justify-between mb-8">
                    <div>
                        <span className="lz-section-label">Departamentos</span>
                        <h2 className="font-display text-4xl md:text-5xl font-bold uppercase tracking-tight">Categorías</h2>
                    </div>
                    <Link to="/productos" className="hidden md:inline-flex lz-btn lz-btn-outline" data-testid="see-all-cats">Ver todo</Link>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 stagger">
                    {cats.slice(0, 8).map((c) => (
                        <Link
                            key={c.id}
                            to={`/categoria/${c.slug}`}
                            className="group block bg-[#0f1419] text-white p-6 border-2 border-[#0f1419] hover:bg-[#f26522] hover:text-[#0f1419] transition-colors"
                            data-testid={`home-cat-${c.slug}`}
                        >
                            <div className="text-[10px] font-bold uppercase tracking-[0.3em] text-[#f26522] group-hover:text-[#0f1419]">Departamento</div>
                            <div className="font-display text-xl md:text-2xl font-bold uppercase mt-2 leading-tight">{c.name}</div>
                            <div className="mt-6 flex items-center gap-2 text-xs uppercase tracking-widest font-bold">
                                Explorar <ArrowRight className="w-3 h-3" />
                            </div>
                        </Link>
                    ))}
                </div>
            </section>

            {/* FEATURED PRODUCTS */}
            <section className="max-w-7xl mx-auto px-4 py-16">
                <div className="flex items-end justify-between mb-8">
                    <div>
                        <span className="lz-section-label">Top ventas</span>
                        <h2 className="font-display text-4xl md:text-5xl font-bold uppercase tracking-tight">Destacados</h2>
                    </div>
                    <button onClick={() => navigate("/productos")} className="hidden md:inline-flex lz-btn lz-btn-outline" data-testid="see-all-products">
                        Ver todo
                    </button>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5 stagger">
                    {featured.map((p) => <ProductCard key={p.id} product={p} />)}
                </div>
                {featured.length === 0 && (
                    <div className="text-sm text-[#0f1419]/60 py-8 text-center border-2 border-dashed border-[#0f1419]/20">Cargando productos...</div>
                )}
            </section>

            {/* CTA banner */}
            <section className="max-w-7xl mx-auto px-4 pb-16">
                <div className="bg-[#0f1419] text-white p-10 md:p-16 grid md:grid-cols-2 gap-8 items-center border-2 border-[#0f1419]">
                    <div>
                        <span className="lz-section-label">¿Eres profesional?</span>
                        <h3 className="font-display text-3xl md:text-5xl font-bold uppercase leading-tight">Cotiza al mayoreo y obtén descuentos especiales.</h3>
                    </div>
                    <div className="md:text-right">
                        <Link to="/productos" className="lz-btn lz-btn-primary" data-testid="cta-shop-pro">Ir al Catálogo <ArrowRight className="w-4 h-4" /></Link>
                    </div>
                </div>
            </section>
        </div>
    );
}

function Stat({ n, label }) {
    return (
        <div>
            <div className="font-display text-3xl md:text-4xl font-bold text-white">{n}</div>
            <div className="text-[11px] uppercase tracking-widest text-white/60 mt-1">{label}</div>
        </div>
    );
}
