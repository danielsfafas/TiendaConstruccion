import "@/App.css";
import { BrowserRouter, Routes, Route, Outlet } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider } from "./context/AuthContext";
import { CartProvider } from "./context/CartContext";
import Header from "./components/Header";
import Footer from "./components/Footer";
import CartDrawer from "./components/CartDrawer";

import HomePage from "./pages/HomePage";
import CatalogPage from "./pages/CatalogPage";
import ProductDetailPage from "./pages/ProductDetailPage";
import CartPage from "./pages/CartPage";
import AdminLoginPage from "./pages/AdminLoginPage";
import AdminLayout from "./pages/AdminLayout";
import AdminDashboard from "./pages/AdminDashboard";
import AdminProducts from "./pages/AdminProducts";
import AdminCategories from "./pages/AdminCategories";

function StoreShell() {
    return (
        <>
            <Header />
            <CartDrawer />
            <Outlet />
            <Footer />
        </>
    );
}

function App() {
    return (
        <div className="App">
            <AuthProvider>
                <CartProvider>
                    <BrowserRouter>
                        <Routes>
                            {/* Storefront */}
                            <Route element={<StoreShell />}>
                                <Route path="/" element={<HomePage />} />
                                <Route path="/productos" element={<CatalogPage />} />
                                <Route path="/categoria/:slug" element={<CatalogPage categoryMode />} />
                                <Route path="/producto/:id" element={<ProductDetailPage />} />
                                <Route path="/carrito" element={<CartPage />} />
                            </Route>

                            {/* Admin */}
                            <Route path="/admin/login" element={<AdminLoginPage />} />
                            <Route path="/admin" element={<AdminLayout />}>
                                <Route index element={<AdminDashboard />} />
                                <Route path="productos" element={<AdminProducts />} />
                                <Route path="categorias" element={<AdminCategories />} />
                            </Route>
                        </Routes>
                    </BrowserRouter>
                    <Toaster position="top-right" richColors closeButton theme="light" />
                </CartProvider>
            </AuthProvider>
        </div>
    );
}

export default App;
