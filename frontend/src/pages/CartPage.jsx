import { Link } from "react-router-dom";
import { useCart } from "../context/CartContext";
import { formatPrice } from "../lib/api";
import { Trash2, Plus, Minus, ArrowLeft, ShoppingBag } from "lucide-react";

export default function CartPage() {
    const { items, updateQty, remove, total, clear } = useCart();

    if (items.length === 0) {
        return (
            <div className="max-w-3xl mx-auto px-4 py-20 text-center" data-testid="cart-empty">
                <ShoppingBag className="w-16 h-16 mx-auto text-[#0f1419]/30" />
                <h1 className="font-display text-4xl font-bold uppercase mt-6">Tu carrito está vacío</h1>
                <p className="text-sm text-[#0f1419]/60 mt-2">Agrega productos del catálogo para empezar a cotizar.</p>
                <Link to="/productos" className="lz-btn lz-btn-primary mt-8 inline-flex">Ver Catálogo</Link>
            </div>
        );
    }

    return (
        <div className="max-w-7xl mx-auto px-4 py-10" data-testid="cart-page">
            <Link to="/productos" className="inline-flex items-center gap-1 text-xs uppercase tracking-widest font-bold mb-6 hover:text-[#f26522]">
                <ArrowLeft className="w-4 h-4" /> Seguir comprando
            </Link>
            <h1 className="font-display text-4xl md:text-5xl font-bold uppercase">Mi Carrito</h1>
            <p className="text-sm text-[#0f1419]/60 font-mono mt-1">{items.length} producto(s)</p>

            <div className="mt-8 grid lg:grid-cols-12 gap-8">
                <div className="lg:col-span-8 border-2 border-[#0f1419]">
                    <table className="w-full">
                        <thead className="bg-[#0f1419] text-white">
                            <tr className="text-[10px] uppercase tracking-widest font-bold">
                                <th className="p-3 text-left">Producto</th>
                                <th className="p-3 hidden sm:table-cell">Precio</th>
                                <th className="p-3">Cant.</th>
                                <th className="p-3 text-right">Total</th>
                                <th className="p-3"></th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[#0f1419]/15">
                            {items.map((it) => (
                                <tr key={it.id} className="text-sm" data-testid={`cart-row-${it.id}`}>
                                    <td className="p-3">
                                        <div className="flex gap-3 items-center">
                                            <div className="w-16 h-16 bg-[#f3f4f6] border border-[#0f1419] flex-shrink-0 overflow-hidden">
                                                {it.image && <img src={it.image} alt={it.name} className="w-full h-full object-cover" />}
                                            </div>
                                            <div className="font-bold leading-tight">{it.name}</div>
                                        </div>
                                    </td>
                                    <td className="p-3 hidden sm:table-cell font-mono">{formatPrice(it.price)}</td>
                                    <td className="p-3">
                                        <div className="inline-flex items-center border border-[#0f1419]">
                                            <button onClick={() => updateQty(it.id, it.qty - 1)} className="w-7 h-7 hover:bg-[#0f1419] hover:text-white"><Minus className="w-3 h-3 mx-auto" /></button>
                                            <span className="w-8 text-center font-bold">{it.qty}</span>
                                            <button onClick={() => updateQty(it.id, it.qty + 1)} className="w-7 h-7 hover:bg-[#0f1419] hover:text-white"><Plus className="w-3 h-3 mx-auto" /></button>
                                        </div>
                                    </td>
                                    <td className="p-3 text-right font-bold">{formatPrice(it.price * it.qty)}</td>
                                    <td className="p-3">
                                        <button onClick={() => remove(it.id)} className="p-1 hover:text-[#f26522]" data-testid={`page-remove-${it.id}`}><Trash2 className="w-4 h-4" /></button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
                <aside className="lg:col-span-4">
                    <div className="border-2 border-[#0f1419] p-6 bg-[#f3f4f6] sticky top-24">
                        <span className="lz-section-label">Resumen</span>
                        <h2 className="font-display text-2xl font-bold uppercase mb-4">Tu Cotización</h2>
                        <div className="space-y-2 text-sm">
                            <div className="flex justify-between"><span>Subtotal</span><span className="font-mono">{formatPrice(total)}</span></div>
                            <div className="flex justify-between text-[#0f1419]/60"><span>Envío</span><span>A calcular</span></div>
                        </div>
                        <div className="border-t-2 border-[#0f1419] mt-4 pt-4 flex justify-between items-end">
                            <span className="text-xs uppercase tracking-widest font-bold">Total</span>
                            <span className="font-display text-3xl font-bold" data-testid="page-cart-total">{formatPrice(total)}</span>
                        </div>
                        <button className="lz-btn lz-btn-primary w-full mt-6" data-testid="checkout-quote-btn" onClick={() => alert("Cotización enviada — te contactaremos para confirmar.")}>
                            Solicitar Cotización
                        </button>
                        <button onClick={clear} className="lz-btn lz-btn-ghost w-full mt-2 text-xs">Vaciar carrito</button>
                    </div>
                </aside>
            </div>
        </div>
    );
}
