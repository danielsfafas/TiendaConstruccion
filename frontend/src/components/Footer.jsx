import { Hammer, Phone, MapPin, Mail } from "lucide-react";
import { Link } from "react-router-dom";

export default function Footer() {
    return (
        <footer className="bg-[#0f1419] text-white mt-16" data-testid="site-footer">
            <div className="max-w-7xl mx-auto px-4 py-12 grid md:grid-cols-4 gap-8">
                <div>
                    <div className="flex items-center gap-2 mb-4">
                        <span className="inline-flex items-center justify-center w-8 h-8 bg-[#f26522] text-[#0f1419]"><Hammer className="w-4 h-4" /></span>
                        <span className="font-display font-bold text-lg uppercase">Ferretería Lozmar</span>
                    </div>
                    <p className="text-sm text-white/60 leading-relaxed">
                        Productos y herramientas profesionales para construcción, plomería y eléctrico desde 1992.
                    </p>
                </div>
                <div>
                    <div className="text-xs font-bold uppercase tracking-[0.3em] text-[#f26522] mb-4">Tienda</div>
                    <ul className="space-y-2 text-sm">
                        <li><Link to="/productos" className="hover:text-[#f26522]">Catálogo</Link></li>
                        <li><Link to="/productos?featured=1" className="hover:text-[#f26522]">Destacados</Link></li>
                        <li><Link to="/carrito" className="hover:text-[#f26522]">Carrito</Link></li>
                        <li><Link to="/admin/login" className="hover:text-[#f26522]">Acceso Admin</Link></li>
                    </ul>
                </div>
                <div>
                    <div className="text-xs font-bold uppercase tracking-[0.3em] text-[#f26522] mb-4">Contacto</div>
                    <ul className="space-y-2 text-sm text-white/80">
                        <li className="flex gap-2 items-start"><Phone className="w-4 h-4 mt-0.5 text-[#f26522]" /> 800 LOZMAR · 800 569 627</li>
                        <li className="flex gap-2 items-start"><Mail className="w-4 h-4 mt-0.5 text-[#f26522]" /> ventas@lozmar.com</li>
                        <li className="flex gap-2 items-start"><MapPin className="w-4 h-4 mt-0.5 text-[#f26522]" /> Av. Industrial 4421, México</li>
                    </ul>
                </div>
                <div>
                    <div className="text-xs font-bold uppercase tracking-[0.3em] text-[#f26522] mb-4">Horario</div>
                    <ul className="space-y-1 text-sm text-white/80 font-mono">
                        <li>Lun–Vie · 8:00–19:00</li>
                        <li>Sábado · 9:00–17:00</li>
                        <li>Domingo · Cerrado</li>
                    </ul>
                </div>
            </div>
            <div className="border-t border-white/10">
                <div className="max-w-7xl mx-auto px-4 py-4 text-xs uppercase tracking-widest text-white/50 flex flex-col md:flex-row md:justify-between gap-2">
                    <span>© {new Date().getFullYear()} Ferretería Lozmar. Todos los derechos reservados.</span>
                    <span>Truper · DeWalt · Comex · CEMEX · Foset</span>
                </div>
            </div>
        </footer>
    );
}
