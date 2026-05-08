from rest_framework.decorators import api_view, renderer_classes
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response


class Responses:
    @staticmethod
    def success(message: str = 'Success', data=None, status=200):
        return Response({
            'status': status,
            'message': message,
            'data': data,
        }, status=status)

    @staticmethod
    def error(message='Error', data=None, status=400):
        return Response({
            'status': status,
            'message': message,
            'data': data,
        }, status=status)

    def updated(message='Update', data=None, status=200):
        return Response({
            'status': status,
            'message': message,
            'data': data,
        }, status=status)

    def deleted(message='Delete', data=None, status=200, error=None):
        return Response({
            'status': status,
            'message': message,
            'data': data,
        }, status=status)

    @staticmethod
    @api_view(['GET'])
    @renderer_classes([JSONRenderer])
    def success1(message: str = 'Success', data=None, status=200):
        return Response({
            'status': status,
            'message': message,
            'data': data,
        }, status=status)