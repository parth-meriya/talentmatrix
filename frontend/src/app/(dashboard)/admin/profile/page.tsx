"use client";

import React from "react";
import ProfileView from "@/components/profile/ProfileView";

export default function SuperAdminProfilePage() {
  return (
    <div className="space-y-6">
      <ProfileView roleFilter="super_admin" />
    </div>
  );
}
