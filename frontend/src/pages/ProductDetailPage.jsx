import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, formatPrice } from "../lib/api";
import { useCart } from "../context/CartContext";
import { Plus, Minus, ShoppingCart, ChevronLeft, Box, Shield, Truck } from "lucide-react";
import { toast } from "sonner";

export default function ProductDetailPage() {
    const { id } = useParams();
    const [product, setProduct] = useState(null);
    const [loading, setLoading] = useState(true);
    const [active, setActive] = useState(0);
    const [qty, setQty] = useState(1);
    const [related, setRelated] = useState([]);
    const { add } = useCart();

    useEffect(() => {
        setLoading(true);
        api.get(`/products/${id}`)
            .then((r) => {
                setProduct(r.data);
                if (r.data.category_id) {
                    api.get("/products", { params: { category_id: r.data.category_id, limit: 4 } })
                        .then((rr) => setRelated((rr.data.items || []).filter((p) => p.id !== r.data.id).slice(0, 3)));
                }
            })
            .catch(() => setProduct(null))
            .finally(() => setLoading(false));
    }, [id]);

    if (loading) return <div className="max-w-7xl mx-auto px-4 py-20 text-center font-mono text-sm">Cargando…</div>;
    if (!product) return (
        <div className="max-w-7xl mx-auto px-4 py-20 text-center">
            <div className="font-display text-3xl font-bold uppercase">Producto no encontrado</div>
            <Link to="/productos" className="lz-btn lz-btn-primary mt-6 inline-flex">Ver catálogo</Link>
        </div>
    );

    const images = product.images?.length ? product.images : [];

    return (
        <div className="max-w-7xl mx-auto px-4 py-8" data-testid="product-detail">
            <Link to="/productos" className="inline-flex items-center gap-1 text-xs uppercase tracking-widest font-bold mb-6 hover:text-[#f26522]" data-testid="back-to-catalog">
                <ChevronLeft className="w-4 h-4" /> Volver al catálogo
            </Link>
            <div className="grid lg:grid-cols-12 gap-10">
                {/* Gallery */}
                <div className="lg:col-span-7 grid grid-cols-12 gap-3">
                    <div className="col-span-2 flex flex-col gap-2">
                        {images.map((img, i) => (
                            <button
                                key={i}
                                type="button"
                                onClick={() => setActive(i)}
                                className={`aspect-square bg-[#f3f4f6] border-2 ${active === i ? "border-[#f26522]" : "border-[#0f1419]/20"} hover:border-[#f26522]`}
                                data-testid={`gallery-thumb-${i}`}
                            >
                                <img src={img} alt={`thumb ${i}`} className="w-full h-full object-cover" />
                            </button>
                        ))}
                    </div>
                    <div className="col-span-10 aspect-square bg-[#f3f4f6] border-2 border-[#0f1419] overflow-hidden">
                        {images[active] ? (
                            <img src={images[active]} alt={product.name} className="w-full h-full object-cover" data-testid="gallery-main" />
                        ) : (
                            <div className="w-full h-full flex items-center justify-center text-[#0f1419]/30"><Box className="w-24 h-24" /></div>
                        )}
                    </div>
                </div>
                {/* Info */}
                <div className="lg:col-span-5">
                    {product.brand && (
                        <div className="text-xs font-bold uppercase tracking-[0.3em] text-[#f26522] mb-2">{product.brand}</div>
                    )}
                    <h1 className="font-display text-3xl md:text-4xl font-bold uppercase leading-tight" data-testid="product-name">{product.name}</h1>
                    {product.sku && <div className="font-mono text-xs text-[#0f1419]/60 mt-2">SKU: {product.sku}</div>}
                    <div className="font-display text-5xl font-bold mt-6" data-testid="product-price">{formatPrice(product.price)}</div>
                    <div className="mt-2 text-xs uppercase tracking-widest font-bold" data-testid="product-stock">
                        {product.stock > 0 ? <span className="text-green-700">En stock · {product.stock} disponibles</span> : <span className="text-red-600">Agotado</span>}
                    </div>

                    <div className="mt-6 prose-lz text-sm text-[#0f1419]/80" dangerouslySetInnerHTML={{ __html: product.description || "" }} data-testid="product-description" />

                    <div className="mt-8 flex items-center gap-3">
                        <div className="flex items-center border-2 border-[#0f1419]">
                            <button onClick={() => setQty((q) => Math.max(1, q - 1))} className="w-10 h-12 hover:bg-[#0f1419] hover:text-white" data-testid="qty-dec"><Minus className="w-4 h-4 mx-auto" /></button>
                            <span className="w-14 text-center font-bold" data-testid="qty-value">{qty}</span>
                            <button onClick={() => setQty((q) => q + 1)} className="w-10 h-12 hover:bg-[#0f1419] hover:text-white" data-testid="qty-inc"><Plus className="w-4 h-4 mx-auto" /></button>
                        </div>
                        <button
                            type="button"
                            onClick={() => { add(product, qty); toast.success(`Agregado: ${product.name}`); }}
                            disabled={product.stock === 0}
                            className="lz-btn lz-btn-primary flex-1"
                            data-testid="add-to-cart-detail"
                        >
                            <ShoppingCart className="w-4 h-4" /> Agregar al carrito
                        </button>
                    </div>

                    <div className="mt-8 grid grid-cols-3 gap-3 text-center text-xs uppercase tracking-wider font-bold">
                        <div className="p-3 border border-[#0f1419]"><Truck className="w-5 h-5 mx-auto mb-1 text-[#f26522]" />Envío 48h</div>
                        <div className="p-3 border border-[#0f1419]"><Shield className="w-5 h-5 mx-auto mb-1 text-[#f26522]" />Garantía</div>
                        <div className="p-3 border border-[#0f1419]"><Box className="w-5 h-5 mx-auto mb-1 text-[#f26522]" />Original</div>
                    </div>

                    {Object.keys(product.specifications || {}).length > 0 && (
                        <div className="mt-8 border-2 border-[#0f1419]">
                            <div className="bg-[#0f1419] text-white px-4 py-2 text-xs font-bold uppercase tracking-widest">Especificaciones</div>
                            <table className="w-full text-sm" data-testid="product-specs">
                                <tbody>
                                    {Object.entries(product.specifications).map(([k, v], idx) => (
                                        <tr key={k} className={idx % 2 ? "bg-[#f3f4f6]" : ""}>
                                            <td className="py-2 px-4 font-bold uppercase text-xs w-1/3 border-t border-[#0f1419]/20">{k}</td>
                                            <td className="py-2 px-4 border-t border-[#0f1419]/20">{String(v)}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>
            </div>

            {related.length > 0 && (
                <section className="mt-16">
                    <h2 className="font-display text-2xl font-bold uppercase mb-6">También te puede interesar</h2>
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
                        {related.map((p) => (
                            <Link key={p.id} to={`/producto/${p.id}`} className="lz-card block" data-testid={`related-${p.id}`}>
                                <div className="aspect-square bg-[#f3f4f6] border-b border-[#0f1419] overflow-hidden">
                                    {p.images?.[0] && <img src={p.images[0]} alt={p.name} className="w-full h-full object-cover" />}
                                </div>
                                <div className="p-4">
                                    <div className="font-bold uppercase line-clamp-2 text-sm">{p.name}</div>
                                    <div className="font-display text-xl font-bold mt-2">{formatPrice(p.price)}</div>
                                </div>
                            </Link>
                        ))}
                    </div>
                </section>
            )}
        </div>
    );
}
