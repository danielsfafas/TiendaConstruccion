import { X, Minus, Plus, Trash2 } from "lucide-react";
import { useCart } from "../context/CartContext";
import { formatPrice } from "../lib/api";
import { Link } from "react-router-dom";
import { useEffect } from "react";

export default function CartDrawer() {
    const { items, open, setOpen, updateQty, remove, total, clear } = useCart();

    useEffect(() => {
        document.body.style.overflow = open ? "hidden" : "";
        return () => { document.body.style.overflow = ""; };
    }, [open]);

    if (!open) return null;

    return (
        <div className="fixed inset-0 z-50 flex" data-testid="cart-drawer">
            <button
                type="button"
                aria-label="Cerrar"
                className="flex-1 bg-black/60"
                onClick={() => setOpen(false)}
                data-testid="cart-overlay"
            />
            <aside className="w-full max-w-md bg-white border-l-2 border-[#0f1419] flex flex-col" >
                <div className="bg-[#0f1419] text-white px-5 py-4 flex items-center justify-between">
                    <div>
                        <div className="text-[10px] font-bold uppercase tracking-[0.3em] text-[#f26522]">Carrito</div>
                        <div className="font-display text-2xl font-bold uppercase">Tu Pedido</div>
                    </div>
                    <button onClick={() => setOpen(false)} className="p-2 hover:bg-[#f26522] hover:text-[#0f1419]" data-testid="cart-close">
                        <X className="w-5 h-5" />
                    </button>
                </div>
                <div className="flex-1 overflow-y-auto">
                    {items.length === 0 ? (
                        <div className="p-8 text-center text-sm text-[#0f1419]/60">
                            Tu carrito está vacío. Agrega productos del catálogo.
                        </div>
                    ) : (
                        <ul className="divide-y divide-[#0f1419]/15">
                            {items.map((it) => (
                                <li key={it.id} className="p-4 flex gap-3" data-testid={`cart-item-${it.id}`}>
                                    <div className="w-20 h-20 bg-[#f3f4f6] border border-[#0f1419] overflow-hidden flex-shrink-0">
                                        {it.image ? <img src={it.image} alt={it.name} className="w-full h-full object-cover" /> : null}
                                    </div>
                                    <div className="flex-1 min-w-0">
                                        <div className="font-bold text-sm leading-tight line-clamp-2">{it.name}</div>
                                        <div className="text-xs font-mono text-[#0f1419]/60 mt-1">{formatPrice(it.price)}</div>
                                        <div className="mt-2 flex items-center gap-1">
                                            <button onClick={() => updateQty(it.id, it.qty - 1)} className="w-7 h-7 border border-[#0f1419] hover:bg-[#f26522]" data-testid={`cart-dec-${it.id}`}>
                                                <Minus className="w-3 h-3 mx-auto" />
                                            </button>
                                            <span className="w-8 text-center text-sm font-bold" data-testid={`cart-qty-${it.id}`}>{it.qty}</span>
                                            <button onClick={() => updateQty(it.id, it.qty + 1)} className="w-7 h-7 border border-[#0f1419] hover:bg-[#f26522]" data-testid={`cart-inc-${it.id}`}>
                                                <Plus className="w-3 h-3 mx-auto" />
                                            </button>
                                            <button onClick={() => remove(it.id)} className="ml-auto w-7 h-7 border border-[#0f1419] hover:bg-[#0f1419] hover:text-white" data-testid={`cart-remove-${it.id}`}>
                                                <Trash2 className="w-3 h-3 mx-auto" />
                                            </button>
                                        </div>
                                    </div>
                                    <div className="font-display font-bold text-lg">{formatPrice(it.price * it.qty)}</div>
                                </li>
                            ))}
                        </ul>
                    )}
                </div>
                {items.length > 0 && (
                    <div className="border-t-2 border-[#0f1419] p-5 bg-[#f3f4f6]">
                        <div className="flex justify-between items-center mb-4">
                            <span className="text-xs uppercase tracking-widest font-bold">Total</span>
                            <span className="font-display text-3xl font-bold" data-testid="cart-total">{formatPrice(total)}</span>
                        </div>
                        <Link to="/carrito" onClick={() => setOpen(false)} className="lz-btn lz-btn-primary w-full" data-testid="cart-view-page">
                            Ver Carrito
                        </Link>
                        <button onClick={clear} className="lz-btn lz-btn-ghost w-full mt-2 text-xs" data-testid="cart-clear">
                            Vaciar carrito
                        </button>
                    </div>
                )}
            </aside>
        </div>
    );
}
