# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Vehicle, resource='transport.vehicle', slug='transport/vehicles', label='Vehicle',
        search_fields=['number', 'plate'], filter_fields=['state', 'route'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'trips': {'model': 'm27_transport.Trip', 'fk': 'vehicle'}, 'fuel': {'model': 'm27_transport.FuelLog', 'fk': 'vehicle'}, 'students': {'model': 'm27_transport.StudentTransport', 'fk': 'route'}}, stats={'active': {'state': 'ACTIVE'}, 'maintenance': {'state': 'MAINTENANCE'}}, sync=False,
        scope_field='created_by', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.Driver, resource='transport.driver', slug='transport/drivers', label='Driver',
        search_fields=['full_name'], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='full_name', sensitive_read=False),
    ModelSpec(
        model=m.Route, resource='transport.route', slug='transport/routes', label='Route',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'stops': {'model': 'm27_transport.RouteStop', 'fk': 'route'}, 'students': {'model': 'm27_transport.StudentTransport', 'fk': 'route'}}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.RouteStop, resource='transport.route_stop', slug='transport/route-stops', label='RouteStop',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='route', sensitive_read=False),
    ModelSpec(
        model=m.StudentTransport, resource='transport.student_transport', slug='transport/student-transports', label='StudentTransport',
        search_fields=[], filter_fields=['student', 'route'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='student__account', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.Trip, resource='transport.trip', slug='transport/trips', label='Trip',
        search_fields=[], filter_fields=['route', 'vehicle', 'date', 'state', 'direction'],
        sensitive={}, workflow={'SCHEDULED': ['STARTED', 'CANCELLED'], 'STARTED': ['IN_TRANSIT', 'DELAYED', 'CANCELLED'], 'IN_TRANSIT': ['COMPLETED', 'DELAYED'], 'DELAYED': ['IN_TRANSIT', 'COMPLETED', 'CANCELLED'], 'COMPLETED': [], 'CANCELLED': []}, workflow_field='state',
        actions={'start': {'to': 'STARTED', 'perm': 'update'}, 'complete': {'to': 'COMPLETED', 'perm': 'update'}, 'delay': {'to': 'DELAYED', 'perm': 'update'}}, tabs={'logs': {'model': 'm27_transport.TripLog', 'fk': 'trip'}}, stats={'in_transit': {'state': 'IN_TRANSIT'}, 'delayed': {'state': 'DELAYED'}, 'completed': {'state': 'COMPLETED'}}, sync=True,
        scope_field='created_by', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.TripLog, resource='transport.trip_log', slug='transport/trip-logs', label='TripLog',
        search_fields=[], filter_fields=['trip', 'student', 'event'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=True,
        scope_field='student__account', title_field='trip', sensitive_read=False),
    ModelSpec(
        model=m.AuthorizedPickup, resource='transport.authorized_pickup', slug='transport/authorized-pickups', label='AuthorizedPickup',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='student__account', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.FuelLog, resource='transport.fuel_log', slug='transport/fuel-logs', label='FuelLog',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='vehicle', sensitive_read=False),
    ModelSpec(
        model=m.VehicleLocation, resource='transport.vehicle_location', slug='transport/vehicle-locations', label='VehicleLocation',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='vehicle', sensitive_read=False),
]
