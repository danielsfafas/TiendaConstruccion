import "@/App.css";
import { BrowserRouter, Routes, Route, Outlet } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider } from "./context/AuthContext";
import Header from "./components/Header";
import Footer from "./components/Footer";

import HomePage from "./pages/HomePage";
import CatalogPage from "./pages/CatalogPage";
import ProductDetailPage from "./pages/ProductDetailPage";
import ContactPage from "./pages/ContactPage";
import AdminLoginPage from "./pages/AdminLoginPage";
import AdminLayout from "./pages/AdminLayout";
import AdminDashboard from "./pages/AdminDashboard";
import AdminProducts from "./pages/AdminProducts";
import AdminCategories from "./pages/AdminCategories";
import AdminSettings from "./pages/AdminSettings";

function StoreShell() {
    return (
        <>
            <Header />
            <Outlet />
            <Footer />
        </>
    );
}

function App() {
    return (
        <div className="App">
            <AuthProvider>
                <BrowserRouter>
                    <Routes>
                        {/* Storefront */}
                        <Route element={<StoreShell />}>
                            <Route path="/" element={<HomePage />} />
                            <Route path="/productos" element={<CatalogPage />} />
                            <Route path="/categoria/:slug" element={<CatalogPage categoryMode />} />
                            <Route path="/producto/:id" element={<ProductDetailPage />} />
                            <Route path="/contacto" element={<ContactPage />} />
                        </Route>

                        {/* Admin */}
                        <Route path="/admin/login" element={<AdminLoginPage />} />
                        <Route path="/admin" element={<AdminLayout />}>
                            <Route index element={<AdminDashboard />} />
                            <Route path="productos" element={<AdminProducts />} />
                            <Route path="categorias" element={<AdminCategories />} />
                            <Route path="configuracion" element={<AdminSettings />} />
                        </Route>
                    </Routes>
                </BrowserRouter>
                <Toaster position="top-right" richColors closeButton theme="light" />
            </AuthProvider>
        </div>
    );
}

export default App;
