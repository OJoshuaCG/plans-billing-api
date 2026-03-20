-- ============================================================
-- ORDEN DE CREACIÓN (respetar dependencias FK):
--   1.  users
--   2.  organizations
--   3.  organization_users
--   4.  plans
--   5.  features
--   6.  plan_features
--   7.  feature_overage_config
--   8.  feature_tier_pricing
--   9.  orders
--  10.  transactions
--  11.  subscriptions
--  12.  subscription_topups
--  13.  overage_records
--  14.  usage_records
-- ============================================================


-- ============================================================
-- 1. USERS
-- Alineada con el modelo ORM en app/models/user.py.
-- is_superuser=1 representa administradores del sistema.
-- ============================================================
CREATE TABLE IF NOT EXISTS `users` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `username` varchar(50) NOT NULL COMMENT 'Nombre de usuario único para login.',
  `email` varchar(255) NOT NULL COMMENT 'Correo electrónico único del usuario.',
  `hashed_password` varchar(255) NOT NULL COMMENT 'Contraseña hasheada (bcrypt/argon2).',
  `full_name` varchar(100) DEFAULT NULL COMMENT 'Nombre completo del usuario.',
  `notes` text DEFAULT NULL COMMENT 'Notas adicionales internas sobre el usuario.',
  `is_active` tinyint(1) NOT NULL DEFAULT 1 COMMENT '0 = cuenta deshabilitada (soft-delete).',
  `is_superuser` tinyint(1) NOT NULL DEFAULT 0 COMMENT '1 = administrador con acceso total al sistema.',
  `last_login_at` datetime DEFAULT NULL COMMENT 'Última vez que el usuario inició sesión.',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_username` (`username`),
  UNIQUE KEY `uq_users_email` (`email`),
  KEY `idx_users_is_active` (`is_active`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Usuarios del sistema. is_superuser=1 para administradores que gestionan planes y features. Usuarios regulares pertenecen a organizations vía organization_users.';


-- ============================================================
-- 2. ORGANIZATIONS
-- Tenants del sistema. Cada organización se suscribe a un plan
-- y consume features según los límites definidos en plan_features.
-- ============================================================
CREATE TABLE IF NOT EXISTS `organizations` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL COMMENT 'Nombre legal o comercial de la organización.',
  `slug` varchar(100) NOT NULL COMMENT 'Identificador URL-safe único. Ej: "acme-corp".',
  `email` varchar(255) DEFAULT NULL COMMENT 'Email de contacto principal de la organización.',
  `phone` varchar(30) DEFAULT NULL COMMENT 'Teléfono de contacto.',
  `country` char(2) DEFAULT NULL COMMENT 'ISO 3166-1 alpha-2. Ej: MX, US, CO.',
  `timezone` varchar(50) NOT NULL DEFAULT 'UTC' COMMENT 'Zona horaria. Ej: America/Mexico_City. Importante para calcular ciclos de facturación.',
  `is_active` tinyint(1) NOT NULL DEFAULT 1 COMMENT '0 = organización suspendida o dada de baja (soft-delete).',
  `metadata` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL COMMENT 'Datos extra sin estructura fija. Ej: {"tax_id":"RFC123","industry":"SaaS"}.' CHECK (json_valid(`metadata`)),
  `created_by` int(10) unsigned DEFAULT NULL COMMENT 'Admin que registró la organización. NULL si fue auto-registro.',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_organizations_slug` (`slug`),
  KEY `idx_organizations_is_active` (`is_active`),
  KEY `fk_org_created_by` (`created_by`),
  CONSTRAINT `fk_org_created_by` FOREIGN KEY (`created_by`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Organizaciones/tenants del sistema. Unidad de facturación: cada org tiene una suscripción activa a un plan y su propio ciclo de facturación.';


-- ============================================================
-- 3. ORGANIZATION_USERS
-- Membresía de usuarios en organizaciones con roles internos.
-- Un usuario puede pertenecer a múltiples organizaciones.
-- ============================================================
CREATE TABLE IF NOT EXISTS `organization_users` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `organization_id` int(10) unsigned NOT NULL COMMENT 'Organización a la que pertenece el usuario.',
  `user_id` int(10) unsigned NOT NULL COMMENT 'Usuario miembro.',
  `role` enum('owner','admin','member') NOT NULL DEFAULT 'member' COMMENT 'owner=fundador con control total de la org; admin=puede gestionar miembros y configuración; member=uso normal según límites del plan.',
  `is_active` tinyint(1) NOT NULL DEFAULT 1 COMMENT '0 = usuario removido de la org sin eliminar su cuenta de usuario.',
  `invited_by` int(10) unsigned DEFAULT NULL COMMENT 'Usuario que envió la invitación. NULL si fue el registro inicial.',
  `joined_at` datetime DEFAULT NULL COMMENT 'Cuándo el usuario aceptó la invitación.',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_org_user` (`organization_id`,`user_id`),
  KEY `fk_ou_user_id` (`user_id`),
  KEY `fk_ou_invited_by` (`invited_by`),
  CONSTRAINT `fk_ou_organization_id` FOREIGN KEY (`organization_id`) REFERENCES `organizations` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_ou_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_ou_invited_by` FOREIGN KEY (`invited_by`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Membresía de usuarios en organizaciones. Un user puede ser miembro de múltiples orgs con distintos roles. El consumo de features se mide a nivel de organización, no de usuario individual.';


-- ============================================================
-- 4. PLANS
-- Catálogo maestro de planes comerciales.
-- Los features y sus límites se definen en plan_features.
-- ============================================================
CREATE TABLE IF NOT EXISTS `plans` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL COMMENT 'Nombre interno. Ej: "Pro", "Enterprise".',
  `slug` varchar(50) NOT NULL COMMENT 'Identificador URL-safe. Ej: "pro", "enterprise". Usado en rutas de la UI y API.',
  `display_name` varchar(150) DEFAULT NULL COMMENT 'Nombre visible al cliente en la UI. Si NULL, se usa `name`.',
  `description` text DEFAULT NULL COMMENT 'Descripción larga visible en la página de precios.',
  `tagline` varchar(255) DEFAULT NULL COMMENT 'Frase corta de marketing. Ej: "Ideal para equipos en crecimiento".',
  `billing_cycle` enum('monthly','yearly','one_time') NOT NULL DEFAULT 'monthly' COMMENT 'Frecuencia de cobro del plan base.',
  `price` decimal(10,2) NOT NULL DEFAULT 0.00 COMMENT 'Precio base del plan en la moneda indicada.',
  `currency` char(3) NOT NULL DEFAULT 'USD' COMMENT 'ISO 4217. Ej: USD, MXN.',
  `is_active` tinyint(1) NOT NULL DEFAULT 1 COMMENT '0 = plan retirado, no asignable. Soft-delete.',
  `is_public` tinyint(1) NOT NULL DEFAULT 1 COMMENT '0 = plan oculto en UI (planes legacy o negociados).',
  `is_featured` tinyint(1) NOT NULL DEFAULT 0 COMMENT '1 = se resalta visualmente en la página de precios.',
  `color` varchar(7) DEFAULT NULL COMMENT 'Color HEX para la UI. Ej: "#4F46E5". Identifica el plan visualmente.',
  `sort_order` smallint(6) NOT NULL DEFAULT 0 COMMENT 'Orden de aparición en la página de precios (menor = primero).',
  `trial_days` smallint(6) NOT NULL DEFAULT 0 COMMENT 'Días de prueba gratuita. 0 = sin trial.',
  `metadata` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL COMMENT 'Datos extra sin estructura fija. Ej: {"badge":"Más popular","cta":"Empieza gratis"}.' CHECK (json_valid(`metadata`)),
  `created_by` int(10) unsigned DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_by` int(10) unsigned DEFAULT NULL,
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `slug` (`slug`),
  KEY `idx_plans_is_active` (`is_active`),
  KEY `idx_plans_is_public` (`is_public`),
  KEY `idx_plans_sort_order` (`sort_order`),
  KEY `fk_plans_created_by` (`created_by`),
  KEY `fk_plans_updated_by` (`updated_by`),
  CONSTRAINT `fk_plans_created_by` FOREIGN KEY (`created_by`) REFERENCES `users` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_plans_updated_by` FOREIGN KEY (`updated_by`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Catálogo maestro de planes. Un plan nunca se elimina físicamente (is_active=0). Los campos display_name, tagline, color y metadata permiten que la UI de precios se configure desde aquí sin tocar código frontend.';


-- ============================================================
-- 5. FEATURES
-- Catálogo de capacidades/recursos que un plan puede incluir.
-- Los límites por plan se definen en plan_features.
-- ============================================================
CREATE TABLE IF NOT EXISTS `features` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `key` varchar(100) NOT NULL COMMENT 'Clave interna usada en código y API. Ej: "whatsapp_messages".',
  `name` varchar(150) NOT NULL COMMENT 'Nombre interno del feature.',
  `display_name` varchar(150) DEFAULT NULL COMMENT 'Nombre visible en la UI de configuración de planes. Si NULL, se usa `name`.',
  `description` text DEFAULT NULL COMMENT 'Descripción larga para tooltips y documentación interna.',
  `value_type` enum('boolean','integer','decimal','unlimited','tier','qualitative') NOT NULL COMMENT 'Define cómo se interpreta y muestra el límite de este feature.',
  `unit` varchar(30) DEFAULT NULL COMMENT 'Unidad de medida para la UI. Ej: "minutos", "GB", "mensajes".',
  `icon` varchar(50) DEFAULT NULL COMMENT 'Nombre del ícono en la librería del frontend. Ej: "message-circle", "phone".',
  `category` varchar(50) DEFAULT NULL COMMENT 'Agrupación para la UI. Ej: "Mensajería", "Llamadas", "Administración".',
  `sort_order` smallint(6) NOT NULL DEFAULT 0 COMMENT 'Orden dentro de su categoría en la UI de comparación de planes.',
  `is_highlighted` tinyint(1) NOT NULL DEFAULT 0 COMMENT '1 = se muestra de forma prominente en la tarjeta del plan (features estrella).',
  `is_active` tinyint(1) NOT NULL DEFAULT 1 COMMENT '0 = feature descontinuado, oculto en UI.',
  `metadata` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL COMMENT 'Datos extra. Ej: {"tooltip":"Incluye llamadas a números locales","badge":"Nuevo"}.' CHECK (json_valid(`metadata`)),
  `created_by` int(10) unsigned DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_by` int(10) unsigned DEFAULT NULL,
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `key` (`key`),
  KEY `idx_feature_category_sort` (`category`,`sort_order`),
  KEY `idx_features_is_active` (`is_active`),
  KEY `fk_features_created_by` (`created_by`),
  KEY `fk_features_updated_by` (`updated_by`),
  CONSTRAINT `fk_features_created_by` FOREIGN KEY (`created_by`) REFERENCES `users` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_features_updated_by` FOREIGN KEY (`updated_by`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Catálogo de features/recursos. Los campos display_name, icon, category y sort_order permiten que la UI de comparación de planes se construya dinámicamente desde la BD sin hardcodear etiquetas o íconos en el frontend.';


-- ============================================================
-- 6. PLAN_FEATURES
-- Asignación de features a planes con su límite/valor.
-- Es la tabla que define qué incluye cada plan y cuánto.
-- ============================================================
CREATE TABLE IF NOT EXISTS `plan_features` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `plan_id` int(10) unsigned NOT NULL COMMENT 'Plan al que pertenece esta configuración.',
  `feature_id` int(10) unsigned NOT NULL COMMENT 'Feature que se configura.',
  `limit_value` varchar(50) NOT NULL COMMENT 'Valor del límite. Ej: "1000", "unlimited", "true", "false", "basic", "tier".',
  `display_value` varchar(100) DEFAULT NULL COMMENT 'Texto visible en la UI para este valor. Ej: "Básico", "Hasta 3", "Avanzado + exportación". Si NULL, se deriva de limit_value.',
  `is_enabled` tinyint(1) NOT NULL DEFAULT 1 COMMENT '0 = feature deshabilitado en este plan. La UI puede mostrar un candado o tacharlo.',
  `sort_order` smallint(6) NOT NULL DEFAULT 0 COMMENT 'Orden de este feature dentro del plan para la UI de comparación.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_plan_feature` (`plan_id`,`feature_id`),
  KEY `fk_pf_feature_id` (`feature_id`),
  CONSTRAINT `fk_pf_feature_id` FOREIGN KEY (`feature_id`) REFERENCES `features` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_pf_plan_id` FOREIGN KEY (`plan_id`) REFERENCES `plans` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Define qué incluye cada plan y cuánto. El campo display_value desacopla el valor interno del texto mostrado en la UI, evitando hardcodear etiquetas en el frontend.';


-- ============================================================
-- 7. FEATURE_OVERAGE_CONFIG
-- Tarifa de exceso (overage) plana por feature y plan.
-- Solo aplica a features con value_type=integer o decimal.
-- ============================================================
CREATE TABLE IF NOT EXISTS `feature_overage_config` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `plan_id` int(10) unsigned NOT NULL COMMENT 'Plan al que aplica esta tarifa de exceso.',
  `feature_id` int(10) unsigned NOT NULL COMMENT 'Feature cuyo exceso se tarifica. Debe ser de value_type integer o decimal.',
  `unit_price` decimal(10,6) NOT NULL COMMENT 'Precio por unidad extra. Ej: 0.015000 por minuto, 0.002500 por SMS.',
  `currency` char(3) NOT NULL DEFAULT 'USD' COMMENT 'ISO 4217. Moneda del precio.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_overage_cfg` (`plan_id`,`feature_id`),
  KEY `fk_foc_feature_id` (`feature_id`),
  CONSTRAINT `fk_foc_feature_id` FOREIGN KEY (`feature_id`) REFERENCES `features` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_foc_plan_id` FOREIGN KEY (`plan_id`) REFERENCES `plans` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Tarifa de overage plano por feature y plan. Se usa para features con value_type integer/decimal. Features con value_type=tier usan feature_tier_pricing en su lugar.';


-- ============================================================
-- 8. FEATURE_TIER_PRICING
-- Precios escalonados por volumen para features con value_type=tier.
-- El precio por unidad baja según cuántas unidades se consuman.
-- ============================================================
CREATE TABLE IF NOT EXISTS `feature_tier_pricing` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `plan_id` int(10) unsigned DEFAULT NULL COMMENT 'Plan al que aplica. NULL = tarifa global (aplica a todos los planes). Con valor = tarifa negociada para ese plan.',
  `feature_id` int(10) unsigned NOT NULL COMMENT 'Feature con precio escalonado. Debe tener value_type = "tier".',
  `tier_from` decimal(15,4) NOT NULL COMMENT 'Inicio del rango (inclusivo). El primer tier siempre inicia en 0.',
  `tier_to` decimal(15,4) DEFAULT NULL COMMENT 'Fin del rango (inclusivo). NULL = sin tope superior (último tier).',
  `unit_price` decimal(10,6) NOT NULL COMMENT 'Precio por unidad dentro de este rango. Ej: 0.003000 USD/msg.',
  `currency` char(3) NOT NULL DEFAULT 'USD' COMMENT 'ISO 4217. Moneda del precio.',
  `sort_order` smallint(6) NOT NULL DEFAULT 0 COMMENT 'Orden de evaluación del tier, siempre de menor a mayor. Crítico para la query de cálculo de fee.',
  PRIMARY KEY (`id`),
  KEY `idx_tier_feature_plan_sort` (`feature_id`,`plan_id`,`sort_order`),
  KEY `fk_ftp_plan_id` (`plan_id`),
  CONSTRAINT `fk_ftp_feature_id` FOREIGN KEY (`feature_id`) REFERENCES `features` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_ftp_plan_id` FOREIGN KEY (`plan_id`) REFERENCES `plans` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Precios escalonados por volumen. El fee por unidad baja según cuántas se consuman en el ciclo. Se evalúa el tier donde cae la cantidad total consumida. Soporta tarifas globales (plan_id=NULL) y negociadas por plan.';


-- ============================================================
-- 9. ORDERS
-- Órdenes de compra. Cada suscripción nueva, upgrade, renovación
-- o top-up genera una orden. Es el historial comercial inmutable.
-- ============================================================
CREATE TABLE IF NOT EXISTS `orders` (
  `id_order` int(11) NOT NULL AUTO_INCREMENT,
  `organization_id` int(10) unsigned NOT NULL COMMENT 'Organización que realiza la compra.',
  `plan_id` int(10) unsigned NOT NULL COMMENT 'Plan al que aplica la orden.',
  `type` enum('new','upgrade','downgrade','renewal','topup') NOT NULL DEFAULT 'new' COMMENT 'new=primera suscripción; upgrade/downgrade=cambio de plan; renewal=renovación del ciclo; topup=paquete adicional de features.',
  `amount` decimal(10,2) NOT NULL DEFAULT 0.00 COMMENT 'Monto antes de impuestos.',
  `tax` decimal(10,2) NOT NULL DEFAULT 0.00 COMMENT 'Impuestos aplicados.',
  `total` decimal(10,2) NOT NULL DEFAULT 0.00 COMMENT 'Monto final: amount + tax. Valor que se cobra al cliente.',
  `currency` char(3) NOT NULL DEFAULT 'USD' COMMENT 'ISO 4217.',
  `status` enum('pending','paid','failed','refunded','canceled') NOT NULL DEFAULT 'pending' COMMENT 'pending=esperando pago; paid=cobrado; failed=cobro fallido; refunded=reembolsado; canceled=cancelado sin cobro.',
  `notes` text DEFAULT NULL COMMENT 'Notas internas (ventas, negociaciones, ajustes manuales).',
  `metadata` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL COMMENT 'Datos extra. Ej: {"discount_pct":15,"promo_code":"LAUNCH25"}.' CHECK (json_valid(`metadata`)),
  `created_by` int(10) unsigned DEFAULT NULL COMMENT 'Admin que creó la orden manualmente. NULL si fue generada automáticamente.',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id_order`),
  KEY `idx_orders_org_status` (`organization_id`,`status`),
  KEY `idx_orders_plan_id` (`plan_id`),
  KEY `fk_orders_created_by` (`created_by`),
  CONSTRAINT `fk_orders_organization_id` FOREIGN KEY (`organization_id`) REFERENCES `organizations` (`id`) ON DELETE NO ACTION,
  CONSTRAINT `fk_orders_plan_id` FOREIGN KEY (`plan_id`) REFERENCES `plans` (`id`) ON DELETE NO ACTION,
  CONSTRAINT `fk_orders_created_by` FOREIGN KEY (`created_by`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Órdenes de compra. Cada suscripción nueva, upgrade, renovación o top-up genera una orden. Historial inmutable de transacciones comerciales. Una orden puede tener múltiples intentos de pago en transactions.';


-- ============================================================
-- 10. TRANSACTIONS
-- Intentos de pago asociados a una orden.
-- Una orden puede tener varios intentos (reintentos tras fallo).
-- Solo el último con status=success es el cobro definitivo.
-- ============================================================
CREATE TABLE IF NOT EXISTS `transactions` (
  `id_transaction` int(11) NOT NULL AUTO_INCREMENT,
  `id_order` int(11) NOT NULL COMMENT 'Orden a la que pertenece este intento de pago.',
  `amount` decimal(10,2) NOT NULL COMMENT 'Monto del intento de pago.',
  `currency` char(3) NOT NULL DEFAULT 'USD' COMMENT 'ISO 4217.',
  `status` enum('pending','success','failed','refunded') NOT NULL DEFAULT 'pending' COMMENT 'Estado del intento de pago.',
  `payment_method` varchar(50) DEFAULT NULL COMMENT 'Método de pago. Ej: card, transfer, cash, wallet.',
  `gateway` varchar(50) DEFAULT NULL COMMENT 'Pasarela de pago usada. Ej: stripe, paypal, conekta, mercadopago.',
  `external_ref` varchar(150) DEFAULT NULL COMMENT 'ID de la transacción en la pasarela. Ej: ch_1Abc... en Stripe. Clave para conciliación.',
  `gateway_response` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL COMMENT 'Respuesta raw de la pasarela para auditoría y debugging.' CHECK (json_valid(`gateway_response`)),
  `processed_at` datetime DEFAULT NULL COMMENT 'Cuándo confirmó la pasarela el resultado (success o failed).',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id_transaction`),
  KEY `idx_transactions_order` (`id_order`),
  KEY `idx_transactions_status` (`status`),
  KEY `idx_transactions_external_ref` (`external_ref`),
  CONSTRAINT `fk_transactions_id_order` FOREIGN KEY (`id_order`) REFERENCES `orders` (`id_order`) ON DELETE NO ACTION
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Intentos de pago por orden. Una orden puede tener múltiples intentos. Solo el último success es el cobro definitivo. gateway_response se guarda para conciliación y debugging.';


-- ============================================================
-- 11. SUBSCRIPTIONS
-- Suscripción activa de una organización a un plan.
-- Una org tiene una sola fila active; upgrades/downgrades
-- cancelan la fila actual y crean una nueva (preserva historial).
-- ============================================================
CREATE TABLE IF NOT EXISTS `subscriptions` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `organization_id` int(10) unsigned NOT NULL COMMENT 'Organización suscrita. FK a organizations.id.',
  `plan_id` int(10) unsigned NOT NULL COMMENT 'Plan contratado actualmente.',
  `status` enum('trialing','active','past_due','paused','canceled') NOT NULL DEFAULT 'active' COMMENT 'Estado del ciclo de vida de la suscripción.',
  `current_period_start` timestamp NOT NULL COMMENT 'Inicio del ciclo facturable activo. No es el 1ro del mes; cada org tiene su propia fecha. Ej: 2025-03-10 00:00:00.',
  `current_period_end` timestamp NOT NULL COMMENT 'Fin del ciclo facturable activo. Ej: 2025-04-10 00:00:00.',
  `trial_ends_at` timestamp NULL DEFAULT NULL COMMENT 'Cuándo expira el trial. NULL si no hay trial.',
  `canceled_at` timestamp NULL DEFAULT NULL COMMENT 'Cuándo el cliente solicitó la cancelación.',
  `overage_enabled` tinyint(1) NOT NULL DEFAULT 0 COMMENT '1 = puede superar el límite; el exceso se cobra al cerrar el ciclo. 0 = se bloquea al llegar al límite.',
  `external_ref` varchar(100) DEFAULT NULL COMMENT 'ID en pasarela de pago. Ej: sub_1Abc... en Stripe.',
  `metadata` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL COMMENT 'Datos extra. Ej: {"discount_pct":15,"notes":"Negociado con ventas"}.' CHECK (json_valid(`metadata`)),
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  `id_order` int(11) DEFAULT NULL COMMENT 'FK a orders.id_order. Orden de compra que originó esta suscripción. NULL solo en registros previos a migración 005.',
  `id_transaction` int(11) DEFAULT NULL COMMENT 'FK a transactions.id_transaction. Transacción de pago asociada (monto=0 para trials). NULL solo en registros previos a migración 005.',
  PRIMARY KEY (`id`),
  KEY `idx_sub_org_status` (`organization_id`,`status`),
  KEY `idx_sub_plan_id` (`plan_id`),
  KEY `idx_sub_period_end` (`current_period_end`),
  KEY `idx_subscriptions_id_order` (`id_order`),
  KEY `idx_subscriptions_id_transaction` (`id_transaction`),
  CONSTRAINT `fk_sub_organization_id` FOREIGN KEY (`organization_id`) REFERENCES `organizations` (`id`) ON DELETE NO ACTION,
  CONSTRAINT `fk_sub_plan_id` FOREIGN KEY (`plan_id`) REFERENCES `plans` (`id`) ON DELETE NO ACTION,
  CONSTRAINT `fk_subscriptions_id_order` FOREIGN KEY (`id_order`) REFERENCES `orders` (`id_order`) ON DELETE SET NULL ON UPDATE NO ACTION,
  CONSTRAINT `fk_subscriptions_id_transaction` FOREIGN KEY (`id_transaction`) REFERENCES `transactions` (`id_transaction`) ON DELETE SET NULL ON UPDATE NO ACTION
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Suscripción de una org a un plan UCaaS (ciclo recurrente). Distinto de orders/provisioned_services que cubren productos individuales. Una org tiene una sola fila active; upgrades/downgrades cancelan la fila actual y crean una nueva, preservando el historial.';


-- ============================================================
-- 12. SUBSCRIPTION_TOPUPS
-- Top-up pre-pagado para ampliar el límite de un feature
-- en el ciclo activo. Al renovar el ciclo los top-ups pasan
-- a expired si tienen saldo remanente.
-- ============================================================
CREATE TABLE IF NOT EXISTS `subscription_topups` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `subscription_id` int(10) unsigned NOT NULL COMMENT 'Suscripción beneficiada.',
  `feature_id` int(10) unsigned NOT NULL COMMENT 'Feature al que se agregan unidades extra.',
  `period_start` timestamp NOT NULL COMMENT 'Ciclo al que aplica (= current_period_start de la suscripción).',
  `period_end` timestamp NOT NULL COMMENT 'Fin del ciclo al que aplica.',
  `quantity_added` decimal(15,4) NOT NULL COMMENT 'Unidades extra compradas. Ej: 500 minutos, 200 SMS.',
  `quantity_used` decimal(15,4) NOT NULL DEFAULT 0.0000 COMMENT 'Cuánto del top-up se ha consumido. Se incrementa igual que usage_records.',
  `price_charged` decimal(10,2) NOT NULL DEFAULT 0.00 COMMENT 'Monto cobrado por este paquete en el momento de la compra. Inmutable tras la compra.',
  `currency` char(3) NOT NULL DEFAULT 'USD' COMMENT 'ISO 4217. Moneda del cobro.',
  `status` enum('active','exhausted','expired') NOT NULL DEFAULT 'active' COMMENT 'active=disponible, exhausted=se agotó antes del cierre, expired=ciclo cerrado con saldo remanente.',
  `purchased_at` timestamp NOT NULL DEFAULT current_timestamp() COMMENT 'Cuándo lo compró el cliente.',
  `external_ref` varchar(100) DEFAULT NULL COMMENT 'ID del cobro en pasarela de pago.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_topup_active` (`subscription_id`,`feature_id`,`period_start`),
  KEY `idx_topup_sub_feature_status` (`subscription_id`,`feature_id`,`status`),
  KEY `fk_st_feature_id` (`feature_id`),
  CONSTRAINT `fk_st_feature_id` FOREIGN KEY (`feature_id`) REFERENCES `features` (`id`) ON DELETE NO ACTION,
  CONSTRAINT `fk_st_subscription_id` FOREIGN KEY (`subscription_id`) REFERENCES `subscriptions` (`id`) ON DELETE NO ACTION
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Top-up pre-pagado para ampliar el límite de un feature en el ciclo activo. Al renovar el ciclo los top-ups pasan a expired si tienen saldo. El historial se preserva para auditoría y facturación.';


-- ============================================================
-- 13. OVERAGE_RECORDS
-- Exceso de consumo post-pagado para orgs con overage_enabled=1.
-- Se cobra al cerrar el ciclo. total_charged es columna generada.
-- ============================================================
CREATE TABLE IF NOT EXISTS `overage_records` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `subscription_id` int(10) unsigned NOT NULL COMMENT 'Suscripción que generó el exceso.',
  `feature_id` int(10) unsigned NOT NULL COMMENT 'Feature que fue rebasado.',
  `period_start` timestamp NOT NULL COMMENT 'Inicio del ciclo donde ocurrió el exceso.',
  `period_end` timestamp NOT NULL COMMENT 'Fin del ciclo donde ocurrió el exceso.',
  `quantity` decimal(15,4) NOT NULL DEFAULT 0.0000 COMMENT 'Total de unidades consumidas en exceso en el ciclo.',
  `unit_price` decimal(10,6) NOT NULL COMMENT 'Precio por unidad extra tomado de feature_overage_config al momento de cerrar el ciclo.',
  `total_charged` decimal(10,2) GENERATED ALWAYS AS (round(`quantity` * `unit_price`,2)) STORED COMMENT 'Monto a cobrar. Columna generada: quantity × unit_price. Nunca desincronizada.',
  `currency` char(3) NOT NULL DEFAULT 'USD' COMMENT 'ISO 4217. Moneda del cobro.',
  `status` enum('pending','invoiced','paid') NOT NULL DEFAULT 'pending' COMMENT 'pending=acumulando en el ciclo, invoiced=facturado al cerrar, paid=cobrado.',
  `invoiced_at` timestamp NULL DEFAULT NULL COMMENT 'Cuándo se generó la factura de este exceso.',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_overage_cycle` (`subscription_id`,`feature_id`,`period_start`),
  KEY `idx_overage_status` (`status`,`period_start`),
  KEY `fk_or_feature_id` (`feature_id`),
  CONSTRAINT `fk_or_feature_id` FOREIGN KEY (`feature_id`) REFERENCES `features` (`id`) ON DELETE NO ACTION,
  CONSTRAINT `fk_or_subscription_id` FOREIGN KEY (`subscription_id`) REFERENCES `subscriptions` (`id`) ON DELETE NO ACTION
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Exceso de consumo post-pagado para orgs con overage_enabled=1. Se cobra al cerrar el ciclo. total_charged es columna generada para evitar desincronización.';


-- ============================================================
-- 14. USAGE_RECORDS
-- Consumo acumulado de cada feature por suscripción y ciclo.
-- Una fila por (suscripción, feature, ciclo). Se incrementa con
-- cada evento de uso. Es la fuente de verdad para detectar
-- si la org llegó al límite del plan_features.limit_value.
-- ============================================================
CREATE TABLE IF NOT EXISTS `usage_records` (
  `id` int(10) unsigned NOT NULL AUTO_INCREMENT,
  `subscription_id` int(10) unsigned NOT NULL COMMENT 'Suscripción que consume el feature.',
  `feature_id` int(10) unsigned NOT NULL COMMENT 'Feature consumido.',
  `period_start` timestamp NOT NULL COMMENT 'Inicio del ciclo de facturación al que pertenece este registro (= current_period_start de la suscripción).',
  `period_end` timestamp NOT NULL COMMENT 'Fin del ciclo de facturación.',
  `quantity` decimal(15,4) NOT NULL DEFAULT 0.0000 COMMENT 'Total acumulado consumido en el ciclo. Se incrementa en cada llamada de uso. Comparar contra plan_features.limit_value para verificar si está dentro del límite.',
  `last_updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp() COMMENT 'Última vez que se incrementó el consumo. Útil para detectar inactividad.',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_usage_cycle` (`subscription_id`,`feature_id`,`period_start`),
  KEY `idx_usage_feature_period` (`feature_id`,`period_start`),
  CONSTRAINT `fk_ur_subscription_id` FOREIGN KEY (`subscription_id`) REFERENCES `subscriptions` (`id`) ON DELETE NO ACTION,
  CONSTRAINT `fk_ur_feature_id` FOREIGN KEY (`feature_id`) REFERENCES `features` (`id`) ON DELETE NO ACTION
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='Consumo acumulado por feature y ciclo. Una fila por (suscripción, feature, ciclo). Se incrementa con cada evento de uso. Fuente de verdad para gate de límites (bloqueo) y cálculo de overage (cobro por exceso).';
